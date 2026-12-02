"""
Fms247 - Servidor central.
Roda no servidor local como servico Windows Fms247 via NSSM.
Porta 9100, dashboard em http://servidor:9100/
"""

from __future__ import annotations

import base64
import configparser
import ipaddress
import json
import logging
import os
import re
import secrets
import socket
import sqlite3
import sys
import threading
import time
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

try:
    import bcrypt
    from fastapi import FastAPI, Request, Response, HTTPException, Depends, Cookie
    from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, FileResponse
    import uvicorn
except ImportError as e:
    # Erro de import critico - escreve diretamente no stderr pro NSSM capturar
    import traceback
    msg = (
        f"FATAL: dependencia Python faltando: {e}\n"
        f"Execute como admin:\n"
        f'  "C:\\Program Files\\Fms247\\venv\\Scripts\\python.exe" -m pip install -r '
        f'"C:\\Program Files\\Fms247\\requirements.txt"\n'
        f"ou rode hotfix_servico_pausado.bat na pasta de instalacao.\n"
    )
    sys.stderr.write(msg)
    traceback.print_exc(file=sys.stderr)
    sys.exit(2)

# Modulos locais
import database
import crypto
import scanner
import ldap_probe
import wmi_probe
import retention


# ---------------------------------------------------------------- CONSTANTES

VERSION = "1.1.14"
APP_NAME = "Fms247"
EMPRESA = "Fms247"

HERE = Path(__file__).resolve().parent

# Pasta operacional separada do <outro-sistema> (importante: o Portal varre
# C:\ProgramData\<outro-sistema>\ pra descobrir maquinas - se o FMS ficasse
# la dentro, apareceria no slideshow das TVs).
if os.name == "nt":
    DATA_DIR = Path(r"C:\ProgramData\Fms247")
else:
    DATA_DIR = HERE.parent / "data"  # dev em Linux
DATA_DIR.mkdir(parents=True, exist_ok=True)

DB_PATH   = str(DATA_DIR / "fms.db")
LOG_DIR   = DATA_DIR / "logs"
LOG_DIR.mkdir(exist_ok=True)
LOG_FILE  = str(LOG_DIR / f"fms-{datetime.now().strftime('%Y-%m-%d')}.log")


# ---------------------------------------------------------------- LOGGING

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
log = logging.getLogger("fms.app")
log.info("=" * 60)
log.info("Fms247 v%s iniciando", VERSION)
log.info("Pasta de dados: %s", DATA_DIR)


# ---------------------------------------------------------------- CONFIG

CONFIG_INI = HERE / "config.ini"
cfg = configparser.ConfigParser()
if CONFIG_INI.exists():
    cfg.read(CONFIG_INI, encoding="utf-8")

PORT = cfg.getint("server", "port", fallback=9100)
HOST = cfg.get("server", "host", fallback="0.0.0.0")


# ---------------------------------------------------------------- LOGO

# Prioridade: PNG (transparente, melhor qualidade) > JPG (legacy fallback).
# Ambos sao convertidos pra base64 e injetados nos templates HTML via data URI,
# evitando um request HTTP separado pelo arquivo.
LOGO_B64 = ""
LOGO_MIME = "image/png"
for _ext, _mime in [("png", "image/png"), ("jpg", "image/jpeg")]:
    _candidate = HERE / "assets" / f"logo.{_ext}"
    if _candidate.exists():
        LOGO_B64 = base64.b64encode(_candidate.read_bytes()).decode("ascii")
        LOGO_MIME = _mime
        log.info("Logo carregada: %s (%d bytes base64)", _candidate.name, len(LOGO_B64))
        break
else:
    log.warning("assets/logo.{png,jpg} nao encontrada - header sem logo")


# ---------------------------------------------------------------- DATABASE

conn = database.init(DB_PATH)
log.info("Banco: %s", DB_PATH)


# ---------------------------------------------------------------- SCAN STATE

scan_state = scanner.ScanState()


# ---------------------------------------------------------------- HELPERS

def now_iso() -> str:
    return datetime.utcnow().isoformat()


# Lock PROCESS-WIDE compartilhado por TODOS os acessos ao SQLite.
# Antes (v1.12.1 e anteriores): db_lock criava um lock NOVO por funcao
# decorada - entao cada funcao tinha seu lock separado e nao serializava
# entre funcoes diferentes. Pior: endpoints read-only (overview, events,
# crash_analysis, user_from_session, etc) nao usavam @db_lock, abrindo
# corrida entre threads que gerava "sqlite3.InterfaceError: bad parameter
# or other API misuse" quando a pagina do host dispara 3 requests em
# paralelo.
#
# RLock (reentrant) permite o mesmo thread entrar varias vezes sem travar,
# necessario pra funcoes ja decoradas que chamam conn.execute internamente.
_DB_LOCK = threading.RLock()


class _ThreadSafeConn:
    """Proxy pra sqlite3.Connection que serializa TODO acesso via _DB_LOCK.
    Resolve corridas entre threads do uvicorn/anyio no Python 3.14+ com
    sqlite3 em check_same_thread=False. Zero refactor no codigo das rotas -
    basta trocar `conn = database.init(...)` por `conn = _ThreadSafeConn(...)`.
    """
    def __init__(self, inner):
        self._inner = inner

    def execute(self, *a, **kw):
        with _DB_LOCK:
            return self._inner.execute(*a, **kw)

    def executemany(self, *a, **kw):
        with _DB_LOCK:
            return self._inner.executemany(*a, **kw)

    def executescript(self, *a, **kw):
        with _DB_LOCK:
            return self._inner.executescript(*a, **kw)

    def commit(self):
        with _DB_LOCK:
            return self._inner.commit()

    def rollback(self):
        with _DB_LOCK:
            return self._inner.rollback()

    def close(self):
        with _DB_LOCK:
            return self._inner.close()

    def cursor(self, *a, **kw):
        with _DB_LOCK:
            return self._inner.cursor(*a, **kw)

    def __getattr__(self, name):
        # Delega qualquer atributo nao previsto (row_factory, isolation_level...)
        return getattr(self._inner, name)


def db_lock(func):
    """Decorator: serializa funcao inteira via _DB_LOCK compartilhado.
    Agora redundante com _ThreadSafeConn (que ja protege cada call), mas
    mantido pra compatibilidade com funcoes que fazem varias operacoes
    em sequencia e precisam serem atomicas (read-modify-write)."""
    def wrapper(*args, **kwargs):
        with _DB_LOCK:
            return func(*args, **kwargs)
    return wrapper


# Re-envolve a conexao global criada acima no proxy thread-safe.
# IMPORTANTE: isso roda durante o import do modulo, ANTES de qualquer
# thread subir (ping_loop, wmi_loop, etc), entao nenhuma chamada em
# andamento pode ficar com a referencia antiga raw.
if not isinstance(conn, _ThreadSafeConn):
    conn = _ThreadSafeConn(conn)
    log.info("SQLite conn envolvida em _ThreadSafeConn (serializa acesso cross-thread)")


# ---------------------------------------------------------------- AUTH

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def check_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode(), password_hash.encode())
    except Exception:
        return False


def make_session(user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    conn.execute(
        "INSERT INTO sessions(token, user_id, created_at, last_activity) VALUES (?, ?, ?, ?)",
        (token, user_id, now_iso(), now_iso()),
    )
    conn.commit()
    return token


def user_from_session(session_token: Optional[str]) -> Optional[dict]:
    if not session_token:
        return None
    row = conn.execute(
        """SELECT u.id, u.username, u.role, s.last_activity
           FROM sessions s JOIN users u ON u.id = s.user_id
           WHERE s.token = ?""",
        (session_token,),
    ).fetchone()
    if not row:
        log.info("Sessao nao encontrada (token invalido ou ja expurgado)")
        return None
    # Expira apos SESSION_IDLE_HOURS sem atividade
    try:
        last = datetime.fromisoformat(row["last_activity"])
    except (TypeError, ValueError):
        log.warning("last_activity invalido na sessao: %r", row["last_activity"])
        return None
    idle = datetime.utcnow() - last
    if idle > timedelta(hours=SESSION_IDLE_HOURS):
        log.info("Sessao expirada por inatividade (%dh sem uso)", int(idle.total_seconds()/3600))
        conn.execute("DELETE FROM sessions WHERE token = ?", (session_token,))
        conn.commit()
        return None
    conn.execute(
        "UPDATE sessions SET last_activity = ? WHERE token = ?",
        (now_iso(), session_token),
    )
    conn.commit()
    return {"id": row["id"], "username": row["username"], "role": row["role"]}


# Parametros de sessao - afetam tanto o servidor (expiracao no banco)
# quanto o cookie do browser (max_age do Set-Cookie).
SESSION_IDLE_HOURS = 30 * 24   # expira apos 30 dias SEM uso
SESSION_COOKIE_MAX_AGE = 30 * 24 * 3600  # 30 dias de validade do cookie


def requires_auth(fms_session: Optional[str] = Cookie(default=None)) -> dict:
    user = user_from_session(fms_session)
    if not user:
        # Log detalhado pra diagnosticar "sessao caindo" sem ficar mudo pro user
        if fms_session:
            log.warning("401: cookie fms_session='%s...' nao resolveu em sessao valida",
                        (fms_session or '')[:8])
        else:
            log.info("401: request sem cookie fms_session")
        raise api_err(401, "api.err.auth_required")
    return user


def requires_admin(user: dict = Depends(requires_auth)) -> dict:
    if user["role"] != "admin":
        raise api_err(403, "api.err.admin_only")
    return user


# ---------------------------------------------------------------- CREDENCIAIS

def get_credential(name: str) -> Optional[dict]:
    row = conn.execute("SELECT encrypted_blob FROM credentials WHERE name = ?", (name,)).fetchone()
    if not row:
        return None
    try:
        return crypto.decrypt(row["encrypted_blob"])
    except Exception as e:
        log.error("Falha ao decifrar credencial '%s': %s", name, e)
        return None


# ---------------------------------------------------------------- SCAN JOB

@db_lock
def run_full_scan():
    """Varre a rede + consulta AD + atualiza tabela hosts."""
    if scan_state.running:
        log.info("Scan ja em andamento, pulando")
        return

    subnets = [s.strip() for s in database.get_config(conn, "subnets").split(",") if s.strip()]
    ad_enabled = database.get_config(conn, "ad_enabled") == "1"

    log.info("Iniciando scan em %s (AD=%s)", subnets, ad_enabled)
    started = datetime.utcnow()
    # IMPORTANTE: usar now_iso() (formato 'YYYY-MM-DD HH:MM:SS' com espaco) em
    # vez de .isoformat() (que retorna 'YYYY-MM-DDTHH:MM:SS.ffffff' com T).
    # Mistura dos dois formatos quebra comparacao string com hosts.first_seen
    # na query de /new_hosts (o caractere 'T' > ' ' em ASCII).
    started_str = now_iso()
    scan_state.start(total=sum(254 for _ in subnets))

    scan_id = conn.execute(
        "INSERT INTO scans(started_at, status) VALUES (?, ?)",
        (started_str, "running"),
    ).lastrowid
    conn.commit()

    # 1) Varredura de rede
    scan_state.set_progress(0, "varrendo rede")
    alive = scanner.scan_all(subnets)
    alive_by_ip = {h["ip"]: h for h in alive}
    alive_by_name = {h["hostname"].upper(): h for h in alive if h["hostname"]}
    log.info("Varredura: %d hosts vivos", len(alive))

    # 2) LDAP AD
    ad_computers = []
    if ad_enabled:
        scan_state.set_progress(50, "consultando AD")
        try:
            cred = get_credential("ad_bind")
            if cred:
                domain = database.get_config(conn, "ad_domain", "dominio.local")
                server = database.get_config(conn, "ad_server") or domain
                ad_computers = ldap_probe.query_computers(
                    server=server,
                    domain=domain,
                    username=cred["username"],
                    password=cred["password"],
                )
            else:
                log.warning("Credencial 'ad_bind' nao cadastrada - pulando AD")
        except Exception as e:
            log.error("Consulta AD falhou: %s", e)

    # 3) Merge / upsert
    scan_state.set_progress(80, "atualizando banco")
    now_s = now_iso()
    hosts_new = 0

    # a) Hosts vivos (fonte: scan)
    for h in alive:
        hostname = (h["hostname"] or h["ip"]).upper()
        existing = conn.execute("SELECT id, first_seen, manual_override FROM hosts WHERE hostname = ?", (hostname,)).fetchone()
        # Classificacao heuristica (scanner.classify_by_name):
        #   1) Portas de impressora abertas -> printer
        #   2) Hostname + MAC vendor combinados: ex: vendor Apple + nome iphone
        #   3) Hostname sozinho (hint keyword)
        #   4) Vendor sozinho (ex: OUI Hikvision sem hostname util -> camera)
        #   5) Portas Windows abertas -> workstation
        detected = scanner.classify_by_name(
            h.get("hostname") or "",
            is_printer_port=h.get("is_printer", False),
            is_windows_port=h.get("is_windows", False),
            vendor_class=h.get("vendor_class"),
        )
        classification = detected or "unknown"
        mac = h.get("mac") or None
        vendor = h.get("vendor") or None

        if existing:
            if existing["manual_override"]:
                # Fixado manualmente - nao mexe classification, atualiza IP/MAC/vendor
                conn.execute(
                    """UPDATE hosts SET ip = ?, mac = COALESCE(?, mac),
                       mac_vendor = COALESCE(?, mac_vendor),
                       last_seen = ?, status = 'online', source = 'scan+ad'
                       WHERE id = ?""",
                    (h["ip"], mac, vendor, now_s, existing["id"]),
                )
            else:
                # Sem override: pode reclassificar, mas nao desfaz server/workstation vindo do AD
                if detected and detected not in ("workstation", "unknown"):
                    conn.execute(
                        """UPDATE hosts SET ip = ?, mac = COALESCE(?, mac),
                           mac_vendor = COALESCE(?, mac_vendor),
                           last_seen = ?, status = 'online', source = 'scan+ad',
                           classification = CASE
                             WHEN classification IN ('server','workstation') THEN classification
                             ELSE ?
                           END
                         WHERE id = ?""",
                        (h["ip"], mac, vendor, now_s, detected, existing["id"]),
                    )
                else:
                    conn.execute(
                        """UPDATE hosts SET ip = ?, mac = COALESCE(?, mac),
                           mac_vendor = COALESCE(?, mac_vendor),
                           last_seen = ?, status = 'online', source = 'scan+ad'
                           WHERE id = ?""",
                        (h["ip"], mac, vendor, now_s, existing["id"]),
                    )
        else:
            conn.execute(
                """INSERT INTO hosts(hostname, ip, mac, mac_vendor, classification,
                   source, first_seen, last_seen, status)
                   VALUES (?, ?, ?, ?, ?, 'scan', ?, ?, 'online')""",
                (hostname, h["ip"], mac, vendor, classification, now_s, now_s),
            )
            hosts_new += 1

    # b) Computadores do AD (fonte: ad)
    for c in ad_computers:
        hostname = c["hostname"].upper()
        if not hostname:
            continue
        existing = conn.execute("SELECT id FROM hosts WHERE hostname = ?", (hostname,)).fetchone()
        classification = ldap_probe.classify_os(c["os"])
        ip = alive_by_name.get(hostname, {}).get("ip")  # pode estar offline
        if existing:
            conn.execute(
                """UPDATE hosts SET os = ?, ou = ?, domain = ?, classification = ?,
                   source = 'scan+ad' WHERE id = ?""",
                (c["os"], c["ou"], database.get_config(conn, "ad_domain"), classification, existing["id"]),
            )
        else:
            conn.execute(
                """INSERT INTO hosts(hostname, ip, os, ou, domain, classification, source,
                   first_seen, last_seen, status)
                   VALUES (?, ?, ?, ?, ?, ?, 'ad', ?, ?, ?)""",
                (hostname, ip, c["os"], c["ou"], database.get_config(conn, "ad_domain"),
                 classification, now_s, now_s if ip else None, "online" if ip else "offline"),
            )
            hosts_new += 1

    # c) Marca como offline quem nao foi visto neste scan
    all_live = {h["hostname"].upper() for h in alive if h["hostname"]}
    all_live.update({c["hostname"].upper() for c in ad_computers if alive_by_name.get(c["hostname"].upper())})
    if all_live:
        placeholders = ",".join("?" * len(all_live))
        conn.execute(
            f"UPDATE hosts SET status = 'offline' WHERE hostname NOT IN ({placeholders})",
            tuple(all_live),
        )

    conn.commit()

    # 4) Finaliza scan
    dur = (datetime.utcnow() - started).total_seconds()
    hosts_total = conn.execute("SELECT COUNT(*) AS c FROM hosts").fetchone()["c"]
    conn.execute(
        """UPDATE scans SET finished_at = ?, duration_sec = ?, hosts_total = ?,
           hosts_new = ?, status = 'finished' WHERE id = ?""",
        (now_iso(), dur, hosts_total, hosts_new, scan_id),
    )
    conn.commit()
    scan_state.finish(hosts_total, hosts_new)
    log.info("Scan finalizado em %.1fs: %d total, %d novos", dur, hosts_total, hosts_new)


# ---------------------------------------------------------------- WMI POLLER

@db_lock
def poll_wmi_one(host_id: int, hostname: str, cred: dict):
    """Coleta WMI de um host e grava metricas."""
    try:
        data = wmi_probe.collect(hostname, cred["username"], cred["password"])
    except Exception as e:
        # Mudado de debug pra warning em v1.10.3 - antes era invisivel por padrao
        # e dificultava diagnostico de "por que a CPU nao aparece".
        log.warning("WMI falhou em %s (user=%s): %s", hostname, cred.get("username"), e)
        return
    log.info("WMI OK em %s: cpu_model=%r cores=%s threads=%s mem=%s os=%r",
             hostname, data.get("cpu_model"), data.get("cpu_cores"),
             data.get("cpu_threads"), data.get("mem_total_bytes"), data.get("os"))
    now_s = now_iso()

    def rec(metric, value):
        if value is None:
            return
        # Procura/cria check wmi do host
        check_row = conn.execute(
            "SELECT id FROM checks WHERE host_id = ? AND kind = 'wmi'",
            (host_id,),
        ).fetchone()
        if not check_row:
            cid = conn.execute(
                "INSERT INTO checks(host_id, kind, interval_sec) VALUES (?, 'wmi', 300)",
                (host_id,),
            ).lastrowid
        else:
            cid = check_row["id"]
        conn.execute(
            "INSERT INTO check_results(check_id, ts, status, value_num, value_text) VALUES (?, ?, 'ok', ?, ?)",
            (cid, now_s, value if isinstance(value, (int, float)) else None, str(metric)),
        )

    if data.get("cpu_pct") is not None:
        rec("cpu_pct", data["cpu_pct"])
    if data.get("mem_total_bytes") and data.get("mem_used_bytes") is not None:
        rec("mem_pct", data["mem_used_bytes"] / data["mem_total_bytes"] * 100)
    for disk in data.get("disks", []):
        rec(f"disk_{disk['name']}_pct", disk["used_pct"])

    # Atualiza last_seen + status + metadados do host.
    # COALESCE(?, existente) mantem o valor atual quando o WMI nao devolveu
    # nada - nao apaga info boa que o agente ja gravou em outra passagem.
    conn.execute(
        """UPDATE hosts SET
             status          = 'online',
             last_seen       = ?,
             os              = COALESCE(?, os),
             cpu_model       = COALESCE(?, cpu_model),
             cpu_cores       = COALESCE(?, cpu_cores),
             cpu_threads     = COALESCE(?, cpu_threads),
             mem_total_bytes = COALESCE(?, mem_total_bytes)
           WHERE id = ?""",
        (
            now_s,
            data.get("os"),
            data.get("cpu_model"),
            data.get("cpu_cores"),
            data.get("cpu_threads"),
            data.get("mem_total_bytes"),
            host_id,
        ),
    )
    conn.commit()


_wmi_loop_warned_no_cred = False


def wmi_loop():
    """Loop permanente: a cada N segundos, coleta WMI dos hosts Windows."""
    global _wmi_loop_warned_no_cred
    while True:
        try:
            interval = int(database.get_config(conn, "wmi_interval_sec", "300"))
            cred = get_credential("wmi_default") or get_credential("ad_bind")
            if not cred:
                # Warning so a cada ciclo onde o estado MUDOU - evita poluir log
                # mas garante que o admin veja que a credencial nao esta cadastrada.
                if not _wmi_loop_warned_no_cred:
                    log.warning(
                        "wmi_loop: sem credencial 'wmi_default' nem 'ad_bind' "
                        "cadastrada. Nenhum host sera pollado por WMI - a CPU, "
                        "memoria e OS dos hosts sem agente nao vao atualizar. "
                        "Cadastre uma credencial de admin do dominio na aba "
                        "Credenciais do painel."
                    )
                    _wmi_loop_warned_no_cred = True
                time.sleep(60)
                continue
            if _wmi_loop_warned_no_cred:
                log.info("wmi_loop: credencial encontrada, retomando polling.")
                _wmi_loop_warned_no_cred = False
            rows = conn.execute(
                """SELECT id, hostname FROM hosts
                   WHERE classification IN ('server', 'workstation')
                     AND status = 'online'"""
            ).fetchall()
            log.info("wmi_loop: ciclo iniciado, %d host(s) elegivel(is) "
                     "(server/workstation online), intervalo=%ds",
                     len(rows), interval)
            ok_count = 0
            fail_count = 0
            for row in rows:
                before = conn.execute("SELECT cpu_model FROM hosts WHERE id=?", (row["id"],)).fetchone()
                try:
                    poll_wmi_one(row["id"], row["hostname"], cred)
                    after = conn.execute("SELECT cpu_model FROM hosts WHERE id=?", (row["id"],)).fetchone()
                    if after and after["cpu_model"]:
                        ok_count += 1
                    else:
                        fail_count += 1
                except Exception as e:
                    fail_count += 1
                    log.warning("wmi_loop: %s levantou %s", row["hostname"], e)
            log.info("wmi_loop: ciclo terminou. %d OK, %d sem cpu_model.",
                     ok_count, fail_count)
            time.sleep(interval)
        except Exception as e:
            log.exception("wmi_loop erro: %s", e)
            time.sleep(60)


# ---------------------------------------------------------------- SCHEDULER

def ping_loop():
    """Loop de verificacao de disponibilidade - roda a cada N segundos (config
    ping_interval_sec, padrao 300s=5min) e atualiza hosts.status/last_seen.

    Importante pra impressoras e hosts sem agente: o scan completo so roda 1x
    por dia, entao sem este loop o status fica estagnado. Com este loop, a
    propagacao de "offline" leva no maximo 2 x intervalo (~10 min).

    Estrategia:
      - Lista todos os hosts com IP conhecido
      - Pinga todos em paralelo (ThreadPoolExecutor, 50 workers)
      - Responde:    status='online', last_seen=now, zera contador de falhas
      - Nao responde: incrementa contador em memoria. Marca offline so apos
                      PING_FAILS_TO_OFFLINE falhas consecutivas (evita blip).
      - Hosts COM agente que fez checkin recentemente ganham passe (muitos
        Windows tem ICMP bloqueado pelo firewall mas o agente HTTP funciona).
    """
    import concurrent.futures
    from scanner import ping as _ping

    # Contador de falhas por hostname (em memoria - estado transiente)
    fails: dict[str, int] = {}
    PING_FAILS_TO_OFFLINE = 2
    AGENT_CHECKIN_GRACE_SEC = 180  # 3 min

    log.info("ping_loop iniciado (intervalo configuravel em ping_interval_sec)")
    import mac_vendor
    while True:
        try:
            interval = int(database.get_config(conn, "ping_interval_sec", "300"))
            # Snapshot de hosts com IP - inclui mac_vendor pra decidir se backfill.
            # Hosts com mac_vendor NULL serao enriquecidos quando o ping passar.
            rows = conn.execute("""
                SELECT h.id, h.hostname, h.ip, h.status, h.mac_vendor,
                       (SELECT a.last_checkin FROM agents a
                         WHERE a.host_id = h.id AND a.revoked = 0
                         ORDER BY a.last_checkin DESC LIMIT 1) AS agent_last_checkin
                  FROM hosts h
                 WHERE h.ip IS NOT NULL AND h.ip != ''
            """).fetchall()

            # Pinga em paralelo. Pra hosts que responderam E tem mac_vendor
            # vazio, tambem resolve o MAC (backfill incremental dos ja descobertos).
            def _probe(row):
                responded = _ping(row["ip"], timeout=1)
                mac = ""
                vendor = None
                vendor_class = None
                if responded and not row["mac_vendor"]:
                    try:
                        mac = mac_vendor.get_mac_for_ip(row["ip"])
                        vinfo = mac_vendor.lookup_vendor(mac) if mac else None
                        if vinfo:
                            vendor = vinfo[0]
                            vendor_class = vinfo[1]
                    except Exception:
                        pass
                return (row["id"], row["hostname"], row["ip"], row["status"],
                        row["agent_last_checkin"], responded, mac, vendor, vendor_class)

            results = []
            with concurrent.futures.ThreadPoolExecutor(max_workers=50) as pool:
                for r in pool.map(_probe, rows):
                    results.append(r)

            now_s = now_iso()
            now_dt = datetime.utcnow()
            online_cnt = 0
            flipped_offline = 0
            flipped_online = 0
            backfilled = 0

            for host_id, hostname, ip, prev_status, agent_checkin, responded, mac, vendor, _vclass in results:
                # Agente vivo recente? ganha passe mesmo sem ping
                agent_fresh = False
                if agent_checkin:
                    try:
                        t = datetime.fromisoformat(str(agent_checkin).replace(" ", "T").replace("Z", ""))
                        if (now_dt - t).total_seconds() < AGENT_CHECKIN_GRACE_SEC:
                            agent_fresh = True
                    except Exception:
                        pass

                if responded or agent_fresh:
                    fails.pop(hostname, None)
                    online_cnt += 1
                    if prev_status != "online":
                        conn.execute(
                            "UPDATE hosts SET status='online', last_seen=? WHERE id=?",
                            (now_s, host_id),
                        )
                        flipped_online += 1
                    else:
                        conn.execute(
                            "UPDATE hosts SET last_seen=? WHERE id=?",
                            (now_s, host_id),
                        )
                    # Backfill de MAC/vendor (so se resolvemos algo util)
                    if mac or vendor:
                        conn.execute(
                            """UPDATE hosts
                                  SET mac = COALESCE(NULLIF(?, ''), mac),
                                      mac_vendor = COALESCE(?, mac_vendor)
                                WHERE id = ?""",
                            (mac, vendor, host_id),
                        )
                        if vendor:
                            backfilled += 1
                else:
                    fails[hostname] = fails.get(hostname, 0) + 1
                    if fails[hostname] >= PING_FAILS_TO_OFFLINE and prev_status != "offline":
                        conn.execute(
                            "UPDATE hosts SET status='offline' WHERE id=?",
                            (host_id,),
                        )
                        flipped_offline += 1

            conn.commit()
            if backfilled:
                log.info("ping_loop: %d hosts enriquecidos com mac_vendor", backfilled)
            if flipped_online or flipped_offline:
                log.info(
                    "ping_loop: %d/%d online, +%d online, +%d offline",
                    online_cnt, len(results), flipped_online, flipped_offline,
                )
            time.sleep(interval)
        except Exception as e:
            log.exception("ping_loop erro: %s", e)
            time.sleep(60)


def scheduler_loop():
    """Dispara scan diario (3:00) e retention diario (3:30)."""
    last_scan_day = None
    last_retention_day = None
    while True:
        try:
            now = datetime.now()
            today = now.date()
            # Scan diario
            if now.hour == 3 and now.minute < 5 and last_scan_day != today:
                log.info("Scan diario disparando")
                threading.Thread(target=run_full_scan, daemon=True).start()
                last_scan_day = today
            # Retention diario
            if now.hour == 3 and now.minute >= 30 and now.minute < 35 and last_retention_day != today:
                log.info("Retention diario disparando")
                retention.run(
                    conn,
                    metrics_days=int(database.get_config(conn, "retention_metrics_days", "7")),
                    events_days=int(database.get_config(conn, "retention_events_days", "180")),
                    results_days=int(database.get_config(conn, "retention_results_days", "30")),
                )
                last_retention_day = today
            time.sleep(60)
        except Exception as e:
            log.exception("scheduler erro: %s", e)
            time.sleep(60)


# ---------------------------------------------------------------- HTML
# O HTML completo esta em dashboard.html.py (modulo dedicado pra nao poluir)

from dashboard_html import MAIN_HTML, LOGIN_HTML, SETUP_HTML
from host_html import HOST_HTML


# ---------------------------------------------------------------- FASTAPI

app = FastAPI(title=APP_NAME, version=VERSION)


@app.middleware("http")
async def refresh_session_cookie(request: Request, call_next):
    """Renova o cookie fms_session (max_age) a cada request valido.

    Sem isso, o cookie expirava 30d APOS o login - mesmo se o user usasse
    o painel diariamente. Agora o browser mantem o cookie "fresh" enquanto
    o user interage com o sistema.
    """
    response = await call_next(request)
    token = request.cookies.get("fms_session")
    # So renova se:
    #  - o request tem cookie valido
    #  - a resposta NAO eh 401 (nao reinjetar cookie em respostas de logout/deslogado)
    #  - a resposta nao esta mandando um Set-Cookie proprio (login, logout)
    if token and response.status_code != 401:
        existing = response.headers.get("set-cookie", "")
        if "fms_session=" not in existing:
            response.set_cookie(
                "fms_session", token,
                httponly=True, samesite="lax",
                max_age=SESSION_COOKIE_MAX_AGE, path="/",
            )
    return response


def is_first_run() -> bool:
    return conn.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"] == 0


# ============ Root / pages ============

import i18n as _i18n
import contextvars as _ctxvars


# ------------- i18n: idioma do request atual (ContextVar) -------------
# Guarda o idioma detectado pelo middleware. Como FastAPI roda async,
# ContextVar e' isolado por request - cada request tem seu proprio idioma
# sem precisar passar `request` em todas as funcoes helper.
_REQ_LANG: "_ctxvars.ContextVar[str]" = _ctxvars.ContextVar("fms_req_lang", default="en")


def _detect_req_lang(request: Request) -> str:
    """Helper: detecta idioma do request.

    Ordem de prioridade (v1.1.7):
      1. Query param ?lang=XX  (seletor acabou de clicar - mais confiavel que
         cookie, porque cookie pode nao estar setado ainda na mesma request)
      2. Cookie fms_lang       (persiste entre navegacoes)
      3. Accept-Language       (fallback do browser)
    """
    q = request.query_params.get("lang", "")
    if q:
        q = q.lower()
        if q in _i18n.SUPPORTED:
            return q
    cookie_lang = request.cookies.get("fms_lang")
    accept = request.headers.get("accept-language")
    return _i18n.detect_lang(cookie_lang, accept)


@app.middleware("http")
async def _set_req_lang(request: Request, call_next):
    """Preenche _REQ_LANG antes de cada request pra api_err() usar."""
    lang = _detect_req_lang(request)
    token = _REQ_LANG.set(lang)
    try:
        return await call_next(request)
    finally:
        _REQ_LANG.reset(token)


def api_err(code: int, key: str, **kwargs) -> HTTPException:
    """Monta HTTPException com mensagem traduzida pro idioma do request atual.
    Uso: `raise api_err(404, 'api.err.host_not_found')`.

    Precisa ser `raise` (nao retorna) - retorno HTTPException pra permitir
    uso em expressoes como `raise api_err(...)`.
    """
    lang = _REQ_LANG.get()
    msg = _i18n.t(lang, key, **kwargs)
    return HTTPException(status_code=code, detail=msg)


def _inject_i18n(html: str, lang: str) -> str:
    """Substitui placeholders __LANG__ e __I18N_JSON__ no HTML pra expor
    o idioma + dicionario de traducoes ao JS da pagina."""
    return (html
        .replace("__LANG__", lang)
        .replace("__I18N_JSON__", _i18n.dict_for_js(lang)))


def _lang_html_response(request: Request, html: str, lang: str) -> HTMLResponse:
    """Retorna HTMLResponse com o html ja injetado. Se o idioma veio via
    ?lang=XX, tambem seta o cookie fms_lang na resposta - assim visitas
    futuras sem query param ja pegam o idioma certo."""
    # Substitui tambem o MIME da logo (png ou jpeg conforme o asset existente)
    html = html.replace("__LOGO_MIME__", LOGO_MIME)
    resp = HTMLResponse(_inject_i18n(html, lang))
    if request.query_params.get("lang", "").lower() in _i18n.SUPPORTED:
        # Grava cookie pro proximo acesso - 1 ano
        resp.set_cookie(
            "fms_lang", lang,
            httponly=False, samesite="lax",
            max_age=365 * 86400, path="/",
        )
    return resp


@app.get("/", response_class=HTMLResponse)
def root(request: Request, fms_session: Optional[str] = Cookie(default=None)):
    lang = _detect_req_lang(request)
    if is_first_run():
        html = (SETUP_HTML
            .replace("__LOGO_B64__", LOGO_B64)
            .replace("__VERSION__", VERSION))
        return _lang_html_response(request, html, lang)
    user = user_from_session(fms_session)
    if not user:
        return RedirectResponse("/login", status_code=303)
    html = (MAIN_HTML
        .replace("__LOGO_B64__", LOGO_B64)
        .replace("__VERSION__", VERSION)
        .replace("__USERNAME__", user["username"])
        .replace("__ROLE__", user["role"]))
    return _lang_html_response(request, html, lang)


@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    lang = _detect_req_lang(request)
    html = LOGIN_HTML.replace("__LOGO_B64__", LOGO_B64).replace("__VERSION__", VERSION)
    return _lang_html_response(request, html, lang)


@app.get("/host/{hostname}", response_class=HTMLResponse)
def host_page(hostname: str, request: Request,
              fms_session: Optional[str] = Cookie(default=None)):
    """Pagina de detalhe de um host. JS carrega os dados via /api/host/<hostname>/overview."""
    user = user_from_session(fms_session)
    if not user:
        return RedirectResponse("/login", status_code=303)
    lang = _detect_req_lang(request)
    # Sanitiza (so pra evitar que caracteres estranhos quebrem o template)
    safe_host = re.sub(r"[^A-Za-z0-9._-]", "", hostname)[:120]
    html = (HOST_HTML
        .replace("__LOGO_B64__", LOGO_B64)
        .replace("__VERSION__", VERSION)
        .replace("__USERNAME__", user["username"])
        .replace("__HOSTNAME__", safe_host))
    return _lang_html_response(request, html, lang)


@app.post("/api/lang")
def set_lang(request: Request,
             fms_session: Optional[str] = Cookie(default=None)):
    """Fallback pra clientes nao-browser (curl, scripts). O front-end do
    dashboard a partir de v1.1.5 seta o cookie direto via document.cookie -
    nao passa mais aqui.

    Retorna JSONResponse com Set-Cookie injetado diretamente nos headers,
    em vez de depender do Response dependency do FastAPI (que em algumas
    configuracoes de middleware nao chega ao cliente)."""
    from fastapi.responses import JSONResponse
    lang = (request.query_params.get("lang") or "").lower()
    if lang not in _i18n.SUPPORTED:
        raise api_err(400, "api.err.bad_lang", values=str(_i18n.SUPPORTED))
    resp = JSONResponse({"ok": True, "lang": lang})
    resp.set_cookie(
        "fms_lang", lang, httponly=False, samesite="lax",
        max_age=365 * 86400, path="/",
    )
    return resp


# ============ Etiquetas / QR code ============
# Import defensivo - se labels.py nao estiver presente (ex: deploy parcial
# em que o arquivo nao foi copiado), o painel sobe mesmo assim. As rotas de
# etiqueta retornam 503 com mensagem clara, e o resto continua funcionando.
try:
    import labels as _labels
    _LABELS_IMPORT_ERR = None
except Exception as _e:
    _labels = None
    _LABELS_IMPORT_ERR = f"{type(_e).__name__}: {_e}"
    log.warning("labels.py nao disponivel: %s - rotas de etiqueta desativadas.",
                _LABELS_IMPORT_ERR)


def _require_labels():
    """Levanta 503 se labels.py nao foi carregado. Usar nas rotas de etiqueta."""
    if _labels is None:
        raise api_err(503, "api.err.labels_unavailable", err=_LABELS_IMPORT_ERR)


def _server_url_from_request(request: Request) -> str:
    """URL base do servidor pro QR code apontar. Prefere o Host header que
    o browser esta usando - evita QR apontando pra 'localhost' quando o
    admin abre o painel por IP ou DNS externo."""
    host = request.headers.get("host") or "localhost:9100"
    proto = request.headers.get("x-forwarded-proto") or "http"
    return f"{proto}://{host}"


@app.get("/host/{hostname}/label", response_class=HTMLResponse)
def host_label(hostname: str, request: Request, fmt: str = "compact",
               fms_session: Optional[str] = Cookie(default=None)):
    """Pagina printavel com a etiqueta de UM host no formato escolhido.

    fmt: 'compact', 'zebra_62x29', 'a4_single', 'a4_grid'
    """
    user = user_from_session(fms_session)
    if not user:
        return RedirectResponse("/login", status_code=303)
    _require_labels()
    if fmt not in _labels.FORMATS:
        raise api_err(400, "api.err.bad_format", opts=str(list(_labels.FORMATS)))
    row = conn.execute(
        "SELECT id, hostname, ip, classification FROM hosts WHERE hostname = ?",
        (hostname,),
    ).fetchone()
    if not row:
        raise api_err(404, "api.err.host_not_found")
    host = dict(row)
    _, renderer = _labels.FORMATS[fmt]
    server_url = _server_url_from_request(request)
    return HTMLResponse(renderer([host], server_url))


@app.get("/api/host/{hostname}/label_preview", response_class=HTMLResponse)
def host_label_preview(hostname: str, request: Request,
                       fms_session: Optional[str] = Cookie(default=None)):
    """SVG inline da etiqueta compacta pra mostrar como preview dentro da
    pagina de detalhe do host. Nao e printavel - so visualizacao."""
    user = user_from_session(fms_session)
    if not user:
        raise api_err(401, "api.err.auth_required")
    _require_labels()
    row = conn.execute(
        "SELECT hostname, ip, classification FROM hosts WHERE hostname = ?",
        (hostname,),
    ).fetchone()
    if not row:
        raise api_err(404, "api.err.host_not_found")
    host = dict(row)
    server_url = _server_url_from_request(request)
    return HTMLResponse(_labels.render_preview(host, server_url))


@app.get("/labels/all", response_class=HTMLResponse)
def labels_all(request: Request, fmt: str = "a4_grid",
               fms_session: Optional[str] = Cookie(default=None)):
    """Baixa TODAS as etiquetas de hosts existentes no sistema, ja alinhadas
    em folha A4 com guia de corte. Default: grid 3x8 (24 por folha)."""
    user = user_from_session(fms_session)
    if not user:
        return RedirectResponse("/login", status_code=303)
    _require_labels()
    if fmt not in _labels.FORMATS:
        raise api_err(400, "api.err.bad_format", opts=str(list(_labels.FORMATS)))
    rows = conn.execute(
        """SELECT id, hostname, ip, classification FROM hosts
           WHERE hostname IS NOT NULL AND hostname != ''
           ORDER BY hostname COLLATE NOCASE"""
    ).fetchall()
    hosts = [dict(r) for r in rows]
    if not hosts:
        return HTMLResponse("<h1>Nenhum host cadastrado</h1>", status_code=404)
    _, renderer = _labels.FORMATS[fmt]
    server_url = _server_url_from_request(request)
    return HTMLResponse(renderer(hosts, server_url))


@app.post("/labels/batch", response_class=HTMLResponse)
async def labels_batch(request: Request, fms_session: Optional[str] = Cookie(default=None)):
    """Gera etiquetas pros hosts selecionados pelo id. Body JSON:
       {host_ids: [1,2,3], fmt: 'a4_grid'}
    """
    user = user_from_session(fms_session)
    if not user:
        raise api_err(401, "api.err.auth_required")
    _require_labels()
    body = await request.json()
    ids = body.get("host_ids") or []
    fmt = body.get("fmt") or "a4_grid"
    if fmt not in _labels.FORMATS:
        raise api_err(400, "api.err.bad_format_short")
    if not ids:
        raise api_err(400, "api.err.no_host_selected")
    # Query segura com placeholders (ids ja tem que ser int)
    try:
        ids_int = [int(x) for x in ids]
    except (ValueError, TypeError):
        raise api_err(400, "api.err.bad_ids")
    placeholders = ",".join("?" * len(ids_int))
    rows = conn.execute(
        f"""SELECT id, hostname, ip, classification FROM hosts
            WHERE id IN ({placeholders}) AND hostname IS NOT NULL AND hostname != ''
            ORDER BY hostname COLLATE NOCASE""",
        tuple(ids_int),
    ).fetchall()
    hosts = [dict(r) for r in rows]
    if not hosts:
        raise api_err(404, "api.err.no_valid_host")
    _, renderer = _labels.FORMATS[fmt]
    server_url = _server_url_from_request(request)
    return HTMLResponse(renderer(hosts, server_url))


@app.get("/api/labels/formats")
def labels_formats(_: dict = Depends(requires_auth)):
    """Lista os formatos de etiqueta disponiveis + se qrcode esta instalado."""
    if _labels is None:
        return {"formats": [], "qr_available": False, "qr_error": _LABELS_IMPORT_ERR}
    return {
        "formats": [{"key": k, "label": v[0]} for k, v in _labels.FORMATS.items()],
        "qr_available": _labels.qr_available(),
        "qr_error": None if _labels.qr_available() else _labels.qr_import_error(),
    }


# ============ Auth ============

@app.post("/api/auth/setup")
async def setup_first_admin(request: Request):
    if not is_first_run():
        raise api_err(409, "api.err.already_setup")
    body = await request.json()
    username = body.get("username", "").strip()
    password = body.get("password", "")
    if len(username) < 3 or len(password) < 6:
        raise api_err(400, "api.err.user_pwd_min")
    conn.execute(
        "INSERT INTO users(username, password_hash, role, created_at) VALUES (?, ?, 'admin', ?)",
        (username, hash_password(password), now_iso()),
    )
    conn.commit()
    log.info("Primeiro admin criado: %s", username)
    return {"ok": True}


@app.post("/api/auth/login")
async def api_login(request: Request, response: Response):
    body = await request.json()
    username = body.get("username", "").strip()
    password = body.get("password", "")
    row = conn.execute("SELECT id, password_hash FROM users WHERE username = ?", (username,)).fetchone()
    if not row or not check_password(password, row["password_hash"]):
        raise api_err(401, "api.err.bad_login")
    token = make_session(row["id"])
    response.set_cookie("fms_session", token, httponly=True, samesite="lax",
                        max_age=SESSION_COOKIE_MAX_AGE, path="/")
    log.info("Login: %s (cookie max_age=%ds = %d dias)", username,
             SESSION_COOKIE_MAX_AGE, SESSION_COOKIE_MAX_AGE // 86400)
    return {"ok": True}


@app.post("/api/auth/logout")
def api_logout(response: Response, fms_session: Optional[str] = Cookie(default=None)):
    if fms_session:
        conn.execute("DELETE FROM sessions WHERE token = ?", (fms_session,))
        conn.commit()
    response.delete_cookie("fms_session")
    return {"ok": True}


# ============ Health ============

@app.get("/api/health")
def health():
    uptime = int(time.time() - _startup_ts)
    return {
        "status":        "ok",
        "version":       VERSION,
        "uptime_sec":    uptime,
        "db_size_bytes": os.path.getsize(DB_PATH) if os.path.exists(DB_PATH) else 0,
    }


# ============ Hosts ============

@app.get("/api/hosts")
def api_hosts(_: dict = Depends(requires_auth)):
    """Lista de hosts com info de agente (versao + ultimo checkin) via LEFT JOIN
    na tabela agents. agent_version=NULL quando nao tem agente instalado."""
    rows = conn.execute("""
        SELECT h.id, h.hostname, h.ip, h.mac, h.mac_vendor, h.domain, h.os, h.ou,
               h.classification, h.source, h.first_seen, h.last_seen, h.status,
               a.version AS agent_version,
               a.last_checkin AS agent_last_checkin
          FROM hosts h
          LEFT JOIN agents a ON a.host_id = h.id AND a.revoked = 0
         ORDER BY h.hostname
    """).fetchall()
    return [dict(r) for r in rows]


@app.get("/api/hosts/{host_id}")
def api_host_detail(host_id: int, _: dict = Depends(requires_auth)):
    row = conn.execute("SELECT * FROM hosts WHERE id = ?", (host_id,)).fetchone()
    if not row:
        raise api_err(404, "api.err.host_not_found")
    host = dict(row)
    # ultimas metricas (via checks/results)
    recent = conn.execute(
        """SELECT cr.ts, cr.value_num, cr.value_text
           FROM check_results cr JOIN checks c ON c.id = cr.check_id
           WHERE c.host_id = ? ORDER BY cr.ts DESC LIMIT 100""",
        (host_id,),
    ).fetchall()
    host["recent_metrics"] = [dict(r) for r in recent]
    # agente associado
    agent = conn.execute(
        "SELECT id, version, enrolled_at, last_checkin FROM agents WHERE host_id = ?",
        (host_id,),
    ).fetchone()
    host["agent"] = dict(agent) if agent else None
    return host


@app.patch("/api/hosts/{host_id}")
async def api_host_update(host_id: int, request: Request, _: dict = Depends(requires_admin)):
    body = await request.json()
    fields = []
    values = []
    for k in ("classification", "notes"):
        if k in body:
            fields.append(f"{k} = ?")
            values.append(body[k])
    if "classification" in body:
        fields.append("manual_override = 1")
    if not fields:
        return {"ok": True}
    values.append(host_id)
    conn.execute(f"UPDATE hosts SET {','.join(fields)} WHERE id = ?", tuple(values))
    conn.commit()
    return {"ok": True}


@app.post("/api/hosts/{host_id}/ping")
def api_host_ping_now(host_id: int, _: dict = Depends(requires_auth)):
    """Ping on-demand - testa agora e atualiza hosts.status/last_seen.

    Usado pelo botao 'Testar conexao agora' na pagina de detalhe. Resposta
    inclui o resultado pra UI poder mostrar na hora.
    """
    row = conn.execute("SELECT ip, hostname FROM hosts WHERE id = ?", (host_id,)).fetchone()
    if not row:
        raise api_err(404, "api.err.host_not_found")
    if not row["ip"]:
        raise api_err(400, "api.err.host_no_ip")
    from scanner import ping as _ping
    responded = _ping(row["ip"], timeout=2)
    now_s = now_iso()
    if responded:
        conn.execute(
            "UPDATE hosts SET status='online', last_seen=? WHERE id=?",
            (now_s, host_id),
        )
    else:
        # Nao marca offline aqui - ping unico pode falhar por 1 pacote perdido.
        # So atualiza last_seen pra registrar que tentamos.
        pass
    conn.commit()
    return {
        "ok":         True,
        "responded":  responded,
        "ip":         row["ip"],
        "hostname":   row["hostname"],
        "checked_at": now_s,
    }


@app.post("/api/hosts/{host_id}/wmi_test")
def api_host_wmi_test(host_id: int, _: dict = Depends(requires_auth)):
    """Testa WMI remoto no host AGORA e retorna o resultado detalhado -
    seja sucesso (com cpu_model/cores/threads/os) ou o erro exato (credencial
    recusada, firewall, host nao resolve, etc).

    Usado pelo botao 'Testar WMI agora' na pagina de detalhe do host. Nao
    espera o wmi_loop - roda sincrono e devolve.
    """
    row = conn.execute("SELECT hostname, ip FROM hosts WHERE id = ?", (host_id,)).fetchone()
    if not row:
        raise api_err(404, "api.err.host_not_found")
    target = row["hostname"] or row["ip"]
    if not target:
        raise api_err(400, "api.err.host_no_ip_hostname")

    cred = get_credential("wmi_default") or get_credential("ad_bind")
    if not cred:
        return {
            "ok": False,
            "stage": "credential",
            "error": "Nenhuma credencial cadastrada em 'wmi_default' nem 'ad_bind'. "
                     "Cadastre uma na aba Credenciais pra Olhar coletar CPU/RAM/OS "
                     "dos hosts sem agente.",
            "target": target,
        }

    try:
        data = wmi_probe.collect(target, cred["username"], cred["password"])
    except Exception as e:
        err = f"{type(e).__name__}: {e}"
        log.warning("WMI test manual falhou em %s: %s", target, err)
        # Pistas por mensagem
        msg_lower = str(e).lower()
        hint = None
        if "access is denied" in msg_lower or "access_denied" in msg_lower or "0x80070005" in msg_lower:
            hint = ("Credencial sem permissao: o usuario precisa ser admin local "
                    "nesse host OU admin do dominio.")
        elif "rpc" in msg_lower or "0x800706ba" in msg_lower:
            hint = ("RPC nao disponivel - provavelmente o firewall do host esta "
                    "bloqueando porta 135/DCOM. Libere 'Windows Management "
                    "Instrumentation (WMI)' na regra de firewall do host.")
        elif "could not be resolved" in msg_lower or "resolver" in msg_lower or "name or service" in msg_lower:
            hint = ("Hostname nao resolve - verifique DNS ou cadastre o host "
                    "pelo IP em vez do nome.")
        elif "logon failure" in msg_lower or "0x8007052e" in msg_lower:
            hint = ("Usuario ou senha invalidos. Confira a credencial 'wmi_default' "
                    "na aba Credenciais - ela deve estar no formato DOMINIO\\user.")
        return {
            "ok": False,
            "stage": "collect",
            "target": target,
            "user": cred["username"],
            "error": err,
            "hint": hint,
        }

    # Sucesso - tambem atualiza o banco ja (nao espera o proximo wmi_loop)
    try:
        poll_wmi_one(host_id, target, cred)
    except Exception as e:
        log.warning("poll_wmi_one apos test falhou: %s", e)

    return {
        "ok": True,
        "target": target,
        "user": cred["username"],
        "cpu_model":   data.get("cpu_model"),
        "cpu_cores":   data.get("cpu_cores"),
        "cpu_threads": data.get("cpu_threads"),
        "mem_total_bytes": data.get("mem_total_bytes"),
        "os": data.get("os"),
        "cpu_pct": data.get("cpu_pct"),
    }


# ============ Discovery ============

@app.post("/api/discovery/scan")
def api_discovery_scan(_: dict = Depends(requires_admin)):
    if scan_state.running:
        return {"ok": False, "message": "scan ja em andamento"}
    threading.Thread(target=run_full_scan, daemon=True).start()
    return {"ok": True, "message": "scan disparado"}


@app.get("/api/discovery/status")
def api_discovery_status(_: dict = Depends(requires_auth)):
    return scan_state.snapshot()


@app.get("/api/discovery/oui_info")
def api_oui_info(_: dict = Depends(requires_auth)):
    """Metadata do cache OUI IEEE (presente? idade? quantidade de entries?)."""
    import mac_vendor
    return mac_vendor.ieee_cache_info()


@app.post("/api/discovery/oui_refresh")
def api_oui_refresh(_: dict = Depends(requires_admin)):
    """Re-baixa o oui.csv do IEEE on-demand. Util se o scanner nao esta
    identificando vendors que deveriam ser conhecidos."""
    import mac_vendor
    return mac_vendor.refresh_ieee_cache_now()


@app.post("/api/discovery/backfill_mac")
def api_discovery_backfill_mac(_: dict = Depends(requires_admin)):
    """Resolve MAC + vendor pra todos os hosts com mac_vendor NULL (ou todos,
    se force=1 for passado). Util pra enriquecer a base que ja existia antes
    da v1.8.0, sem precisar rodar o scan completo.

    Pings rapidos pra popular a ARP, depois leitura do ARP, depois lookup OUI.
    Pula hosts sem IP (ARP nao funciona).

    Query params:
      ?force=1 - re-resolve mesmo hosts que ja tem mac_vendor (default: so os NULL)
    """
    import concurrent.futures
    import mac_vendor
    from scanner import ping as _ping

    only_null = True  # default
    try:
        from fastapi import Request as _R  # ja importado no topo
    except Exception:
        pass
    # (query params processados pelo FastAPI via assinatura adaptada abaixo)

    where = "WHERE ip IS NOT NULL AND ip != ''"
    if only_null:
        where += " AND (mac_vendor IS NULL OR mac_vendor = '')"
    rows = conn.execute(f"SELECT id, ip FROM hosts {where}").fetchall()
    if not rows:
        return {"ok": True, "scanned": 0, "resolved": 0, "message": "nenhum host pendente"}

    def _probe(row):
        # Primeiro ping pra garantir ARP populado
        _ping(row["ip"], timeout=1)
        mac = mac_vendor.get_mac_for_ip(row["ip"])
        vinfo = mac_vendor.lookup_vendor(mac) if mac else None
        return (row["id"], mac, vinfo[0] if vinfo else None, vinfo[1] if vinfo else None)

    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=50) as pool:
        for r in pool.map(_probe, rows):
            results.append(r)

    resolved = 0
    now_s = now_iso()
    for host_id, mac, vendor, vclass in results:
        if not (mac or vendor):
            continue
        conn.execute(
            """UPDATE hosts
                  SET mac = COALESCE(NULLIF(?, ''), mac),
                      mac_vendor = COALESCE(?, mac_vendor)
                WHERE id = ?""",
            (mac, vendor, host_id),
        )
        if vendor:
            resolved += 1
            # Se o host era 'unknown', tenta reclassificar com o novo vendor
            if vclass:
                conn.execute(
                    """UPDATE hosts
                         SET classification = ?
                       WHERE id = ?
                         AND manual_override = 0
                         AND classification IN ('unknown', NULL)""",
                    (vclass, host_id),
                )
    conn.commit()
    log.info("Backfill de MAC vendor: %d/%d resolvidos", resolved, len(rows))
    return {
        "ok":       True,
        "scanned":  len(rows),
        "resolved": resolved,
        "message":  f"{resolved} de {len(rows)} hosts enriquecidos com MAC vendor",
    }


@app.get("/api/discovery/history")
def api_discovery_history(_: dict = Depends(requires_auth)):
    rows = conn.execute(
        "SELECT * FROM scans ORDER BY started_at DESC LIMIT 20"
    ).fetchall()
    return [dict(r) for r in rows]


@app.get("/api/discovery/scans/{scan_id}/new_hosts")
def api_discovery_scan_new(scan_id: int, _: dict = Depends(requires_auth)):
    """Lista os hosts descobertos num scan especifico (clique no numero da
    coluna 'Novos' na pagina de Descoberta).

    Usa hosts.first_seen vs scan.started_at/finished_at pra identificar.
    O scan pode ter sido muito rapido (ms), entao aceita hosts com
    first_seen >= scan.started_at e <= scan.finished_at + 2 segundos de
    margem (relogio do insert vs o do UPDATE final do scan).
    """
    scan = conn.execute(
        "SELECT id, started_at, finished_at, hosts_new FROM scans WHERE id = ?",
        (scan_id,),
    ).fetchone()
    if not scan:
        raise api_err(404, "api.err.scan_not_found")

    started = scan["started_at"]
    finished = scan["finished_at"] or started

    # Scans ate v1.7.0 gravaram started_at com .isoformat() ('YYYY-MM-DDTHH:...
    # ...MM:SS.ffffff') enquanto hosts.first_seen usa 'YYYY-MM-DD HH:MM:SS'.
    # SQLite datetime() normaliza ambos pro mesmo formato (' ' sep, sem micro),
    # fazendo a comparacao funcionar pros scans antigos. A v1.7.1+ grava
    # started_at ja normalizado no insert.
    # Margem de +2s pra cobrir diferenca entre insert e UPDATE do scan.
    rows = conn.execute(
        """SELECT id, hostname, ip, mac, os, ou, classification, source,
                  first_seen, status
             FROM hosts
            WHERE datetime(first_seen) >= datetime(?)
              AND datetime(first_seen) <= datetime(?, '+2 seconds')
            ORDER BY classification, hostname""",
        (started, finished),
    ).fetchall()
    return {
        "scan": {
            "id":          scan["id"],
            "started_at":  started,
            "finished_at": scan["finished_at"],
            "hosts_new":   scan["hosts_new"],
        },
        "hosts": [dict(r) for r in rows],
    }


# ============ Credentials ============

@app.get("/api/credentials")
def api_credentials_list(_: dict = Depends(requires_admin)):
    rows = conn.execute("SELECT id, name, kind, created_at FROM credentials ORDER BY name").fetchall()
    return [dict(r) for r in rows]


@app.post("/api/credentials")
async def api_credentials_create(request: Request, _: dict = Depends(requires_admin)):
    body = await request.json()
    name = body.get("name", "").strip()
    kind = body.get("kind", "windows")
    username = body.get("username", "")
    password = body.get("password", "")
    if not name or not username or not password:
        raise api_err(400, "api.err.name_user_pwd_required")
    blob = crypto.encrypt({"username": username, "password": password})
    conn.execute(
        "INSERT OR REPLACE INTO credentials(name, kind, encrypted_blob, created_at) VALUES (?, ?, ?, ?)",
        (name, kind, blob, now_iso()),
    )
    conn.commit()
    log.info("Credencial '%s' criada/atualizada", name)
    return {"ok": True}


@app.delete("/api/credentials/{cid}")
def api_credentials_delete(cid: int, _: dict = Depends(requires_admin)):
    conn.execute("DELETE FROM credentials WHERE id = ?", (cid,))
    conn.commit()
    return {"ok": True}


@app.post("/api/credentials/{cid}/test")
async def api_credentials_test(cid: int, request: Request, _: dict = Depends(requires_admin)):
    body = await request.json()
    target = body.get("target", "")
    if not target:
        raise api_err(400, "api.err.target_required")
    row = conn.execute("SELECT name, encrypted_blob FROM credentials WHERE id = ?", (cid,)).fetchone()
    if not row:
        raise api_err(404, "api.err.cred_not_found")
    cred = crypto.decrypt(row["encrypted_blob"])
    ok, msg = wmi_probe.test_connection(target, cred["username"], cred["password"])
    return {"ok": ok, "message": msg}


# ============ Agents ============

@app.post("/api/agents/enroll")
async def api_agent_enroll(request: Request):
    body = await request.json()
    hostname = body.get("hostname", "").upper().strip()
    mac = body.get("mac", "")
    domain = body.get("domain", "")
    os_str = body.get("os", "")
    version = body.get("version", "")
    if not hostname:
        raise api_err(400, "api.err.hostname_required")

    # IP de origem da conexao TCP (o agente faz POST direto, sem proxy em LAN)
    # Serve pra popular hosts.ip no primeiro enroll, antes do scan descobrir.
    client_ip = request.client.host if request.client else None

    now_s = now_iso()
    # Cria/acha host
    host = conn.execute("SELECT id FROM hosts WHERE hostname = ?", (hostname,)).fetchone()
    if not host:
        conn.execute(
            """INSERT INTO hosts(hostname, ip, mac, domain, os, classification, source,
               first_seen, last_seen, status)
               VALUES (?, ?, ?, ?, ?, 'workstation', 'agent', ?, ?, 'online')""",
            (hostname, client_ip, mac, domain, os_str, now_s, now_s),
        )
        host_id = conn.execute("SELECT id FROM hosts WHERE hostname = ?", (hostname,)).fetchone()["id"]
    else:
        host_id = host["id"]
        # Atualiza IP tambem - DHCP pode ter trocado desde o ultimo enroll.
        # COALESCE mantem o valor antigo se o client_ip for None (impossivel
        # em LAN, mas defensivo).
        conn.execute("UPDATE hosts SET ip = COALESCE(?, ip), mac = ?, domain = ?, os = ? WHERE id = ?",
                     (client_ip, mac, domain, os_str, host_id))

    # Cria agente ou reusa. Se existir (mesmo revogado), reaproveita o record:
    # - Gera token novo (invalida o antigo)
    # - DESREVOGA (revoked=0)
    # - Atualiza version com o valor que o agente acabou de informar
    # Isso permite o fluxo "re-detectar versao": admin revoga -> agente da 403
    # -> apaga token.dat -> re-enrolla -> envia version real da instalacao atual.
    agent = conn.execute("SELECT id, token, revoked FROM agents WHERE host_id = ?", (host_id,)).fetchone()
    if agent:
        if agent["revoked"]:
            # Re-enroll de agente revogado: gera token novo e desrevoga
            token = str(uuid.uuid4())
            conn.execute(
                """UPDATE agents SET token = ?, version = ?, revoked = 0,
                   last_checkin = ?, enrolled_at = ? WHERE id = ?""",
                (token, version, now_s, now_s, agent["id"]),
            )
            log.info("Agente re-enrolado (desrevogado): %s versao=%s", hostname, version)
        else:
            token = agent["token"]
            conn.execute("UPDATE agents SET version = ?, last_checkin = ? WHERE id = ?",
                         (version, now_s, agent["id"]))
    else:
        token = str(uuid.uuid4())
        conn.execute(
            """INSERT INTO agents(host_id, token, version, enrolled_at, last_checkin)
               VALUES (?, ?, ?, ?, ?)""",
            (host_id, token, version, now_s, now_s),
        )
    conn.commit()
    log.info("Agente enrolado: %s (host_id=%d)", hostname, host_id)
    return {"ok": True, "token": token, "interval_sec": 60}


# Regex que detecta "Fms247-Agent/X.Y.Z" no User-Agent do agente (v1.6.0+).
# Agentes antigos (<=v1.5.0) usam User-Agent padrao do requests ('python-requests/2.x'),
# que nao bate - esses continuam reportando a version antiga que ficou guardada
# no enroll. Reinstalando o agente novo, o User-Agent passa a informar correto.
_AGENT_UA_RE = re.compile(r"Fms247-Agent/([0-9]+\.[0-9]+\.[0-9]+)")


def _touch_agent_version(agent_id: int, current_version: str | None, request: Request) -> None:
    """Se o User-Agent tras versao diferente da guardada, atualiza. Zero custo
    quando nao muda (o UPDATE so roda em caso de diff). Resiliente a headers
    ausentes - em erro, apenas loga e segue sem atualizar."""
    try:
        ua = request.headers.get("user-agent", "")
        m = _AGENT_UA_RE.search(ua)
        if not m:
            return
        detected = m.group(1)
        if detected != current_version:
            conn.execute("UPDATE agents SET version = ? WHERE id = ?", (detected, agent_id))
            log.info("Agent %d versao %s -> %s (via User-Agent)", agent_id, current_version, detected)
    except Exception as e:
        log.debug("_touch_agent_version: %s", e)


@app.post("/api/agents/{token}/metrics")
async def api_agent_metrics(token: str, request: Request):
    agent = conn.execute(
        "SELECT id, host_id, version, revoked FROM agents WHERE token = ?", (token,)
    ).fetchone()
    if not agent or agent["revoked"]:
        raise api_err(403, "api.err.bad_token")
    _touch_agent_version(agent["id"], agent["version"], request)
    body = await request.json()
    now_s = now_iso()
    client_ip = request.client.host if request.client else None
    metrics = body.get("metrics", {})
    for name, value in metrics.items():
        try:
            conn.execute(
                "INSERT INTO agent_metrics(agent_id, ts, metric, value) VALUES (?, ?, ?, ?)",
                (agent["id"], now_s, name, float(value)),
            )
        except (TypeError, ValueError):
            pass
    conn.execute("UPDATE agents SET last_checkin = ? WHERE id = ?", (now_s, agent["id"]))
    # Atualiza hosts.last_seen + status + ip. COALESCE mantem o valor antigo
    # caso client_ip venha None (defensivo pra ambientes com proxy reverso).
    conn.execute(
        "UPDATE hosts SET last_seen = ?, status = 'online', ip = COALESCE(?, ip) WHERE id = ?",
        (now_s, client_ip, agent["host_id"]),
    )
    conn.commit()
    return {"ok": True}


@app.post("/api/agents/{token}/events")
async def api_agent_events(token: str, request: Request):
    agent = conn.execute(
        "SELECT id, version, revoked FROM agents WHERE token = ?", (token,)
    ).fetchone()
    if not agent or agent["revoked"]:
        raise api_err(403, "api.err.bad_token")
    _touch_agent_version(agent["id"], agent["version"], request)
    body = await request.json()
    now_s = now_iso()
    for ev in body.get("events", []):
        conn.execute(
            """INSERT INTO agent_events(agent_id, ts, severity, source, message)
               VALUES (?, ?, ?, ?, ?)""",
            (agent["id"], ev.get("ts", now_s),
             ev.get("severity", "info"), ev.get("source", ""), ev.get("message", "")),
        )
    conn.commit()
    return {"ok": True}


@app.post("/api/agents/{token}/hwinfo")
async def api_agent_hwinfo(token: str, request: Request):
    """Recebe info de hardware do host (agente v1.1.0+). Idempotente: sobrescreve
    os campos informados. Enviado no enroll e 1x por dia pelo agente."""
    agent = conn.execute(
        "SELECT a.id AS agent_id, a.host_id, a.version, a.revoked FROM agents a WHERE a.token = ?", (token,)
    ).fetchone()
    if not agent or agent["revoked"]:
        raise api_err(403, "api.err.bad_token")
    _touch_agent_version(agent["agent_id"], agent["version"], request)
    body = await request.json()
    fields = []
    values = []
    for key in ("manufacturer", "model", "cpu_model", "cpu_cores", "cpu_threads", "mem_total_bytes"):
        if key in body and body[key] not in (None, ""):
            fields.append(f"{key} = ?")
            values.append(body[key])
    if fields:
        values.append(agent["host_id"])
        conn.execute(f"UPDATE hosts SET {','.join(fields)} WHERE id = ?", tuple(values))
        conn.commit()
    return {"ok": True, "updated": len(fields)}


@app.post("/api/agents/{token}/procs")
async def api_agent_procs(token: str, request: Request):
    """Recebe snapshot dos top-N processos do host (agente v1.1.0+).

    Body: {procs: [{name, cpu, ram_mb, pid}, ...]}
    Guardado em agent_events com source='procs_snapshot' e message=JSON.
    O endpoint /api/host/<hostname>/overview le o mais recente."""
    agent = conn.execute(
        "SELECT id, version, revoked FROM agents WHERE token = ?", (token,)
    ).fetchone()
    if not agent or agent["revoked"]:
        raise api_err(403, "api.err.bad_token")
    _touch_agent_version(agent["id"], agent["version"], request)
    body = await request.json()
    procs = body.get("procs", [])[:20]  # cap pra evitar flood
    if not isinstance(procs, list):
        raise api_err(400, "api.err.procs_must_be_list")
    # v1.12.0+: mantem 24h de historico de snapshots pra permitir diagnostico
    # de travamento (saber o que estava rodando na hora do crash). Antes,
    # sobrescrevia todo ciclo e perdia essa informacao.
    conn.execute(
        """DELETE FROM agent_events
           WHERE agent_id = ? AND source = 'procs_snapshot'
             AND ts < datetime('now', '-24 hours')""",
        (agent["id"],),
    )
    conn.execute(
        """INSERT INTO agent_events(agent_id, ts, severity, source, message)
           VALUES (?, ?, 'info', 'procs_snapshot', ?)""",
        (agent["id"], now_iso(), json.dumps(procs)),
    )
    conn.commit()
    return {"ok": True, "count": len(procs)}


@app.post("/api/agents/{token}/session")
async def api_agent_session(token: str, request: Request):
    """Recebe lista de usuarios logados no host (agente v1.2.0+).

    Body: {users: [{name, terminal, logged_at}]}
    logged_at eh epoch em segundos (float). Lista vazia = ninguem logado.
    Guardamos como JSON em hosts.logged_users + timestamp em logged_users_at.
    """
    agent = conn.execute(
        "SELECT a.id, a.host_id, a.version, a.revoked FROM agents a WHERE a.token = ?", (token,)
    ).fetchone()
    if not agent or agent["revoked"]:
        raise api_err(403, "api.err.bad_token")
    _touch_agent_version(agent["id"], agent["version"], request)
    body = await request.json()
    users = body.get("users", []) or []
    if not isinstance(users, list):
        raise api_err(400, "api.err.users_must_be_list")
    # Filtra entradas invalidas (sem nome) e normaliza
    clean = []
    for u in users[:10]:
        name = (u.get("name") or "").strip()
        if not name:
            continue
        clean.append({
            "name":      name,
            "terminal":  (u.get("terminal") or "").strip() or None,
            "logged_at": u.get("logged_at"),
        })
    conn.execute(
        "UPDATE hosts SET logged_users = ?, logged_users_at = ? WHERE id = ?",
        (json.dumps(clean), now_iso(), agent["host_id"]),
    )
    conn.commit()
    return {"ok": True, "count": len(clean)}


@app.get("/api/agents/{token}/version")
def api_agent_version(token: str):
    agent = conn.execute("SELECT id, revoked FROM agents WHERE token = ?", (token,)).fetchone()
    if not agent or agent["revoked"]:
        raise api_err(403, "api.err.bad_token")
    current = _latest_agent_version()
    return {"latest": current, "download_url": "/download/agente"}


@app.get("/api/agents")
def api_agents_list(_: dict = Depends(requires_auth)):
    rows = conn.execute(
        """SELECT a.id, a.token, a.version, a.enrolled_at, a.last_checkin, a.revoked,
                  h.hostname, h.ip, h.os, h.id AS host_id
           FROM agents a JOIN hosts h ON h.id = a.host_id
           ORDER BY h.hostname"""
    ).fetchall()
    agents = [dict(r) for r in rows]

    # Enriquece com as ultimas metricas de cada agente (ultimos 10 min).
    # Faz uma query so, usa ROW_NUMBER pra pegar o valor mais recente de cada
    # (agent_id, metric). Mais rapido que uma query por agente.
    metrics_rows = conn.execute("""
        WITH latest AS (
          SELECT agent_id, metric, value,
                 ROW_NUMBER() OVER (PARTITION BY agent_id, metric ORDER BY ts DESC) AS rn
          FROM agent_metrics
          WHERE ts > datetime('now', '-10 minutes')
        )
        SELECT agent_id, metric, value FROM latest WHERE rn = 1
    """).fetchall()
    by_agent: dict = {}
    for r in metrics_rows:
        by_agent.setdefault(r["agent_id"], {})[r["metric"]] = r["value"]
    for a in agents:
        a["latest_metrics"] = by_agent.get(a["id"], {})
    return agents


@app.get("/api/agents/{agent_id}/metrics")
def api_agent_metrics_history(agent_id: int, metric: str = "", hours: int = 24, _: dict = Depends(requires_auth)):
    """Historico de uma metrica especifica de um agente (default: ultimas 24h)."""
    args = [agent_id]
    sql = """SELECT ts, metric, value FROM agent_metrics
             WHERE agent_id = ? AND ts > datetime('now', ?)"""
    args.append(f"-{int(hours)} hours")
    if metric:
        sql += " AND metric = ?"
        args.append(metric)
    sql += " ORDER BY ts ASC LIMIT 2000"
    rows = conn.execute(sql, tuple(args)).fetchall()
    return [dict(r) for r in rows]


def _collect_server_snapshot(agent_id: int) -> dict:
    """Helper: metricas latest + volumes + historico 2h pra um agent_id."""
    out = {}
    latest_rows = conn.execute("""
        WITH latest AS (
          SELECT metric, value, ROW_NUMBER() OVER (PARTITION BY metric ORDER BY ts DESC) AS rn
          FROM agent_metrics WHERE agent_id = ? AND ts > datetime('now', '-30 minutes')
        )
        SELECT metric, value FROM latest WHERE rn = 1
    """, (agent_id,)).fetchall()
    latest = {r["metric"]: r["value"] for r in latest_rows}
    out["latest"] = latest

    volumes = []
    disk_names = set()
    for k in latest.keys():
        m = re.match(r"^disk_(.+?)_pct$", k)
        if m:
            disk_names.add(m.group(1))
    for name in sorted(disk_names):
        volumes.append({
            "name":        name.upper() + ":",
            "pct":         latest.get(f"disk_{name}_pct"),
            "free_bytes":  latest.get(f"disk_{name}_free_bytes"),
            "total_bytes": latest.get(f"disk_{name}_total_bytes"),
        })
    out["volumes"] = volumes

    hist_rows = conn.execute("""
        SELECT ts, metric, value FROM agent_metrics
         WHERE agent_id = ? AND metric IN ('cpu_pct', 'mem_pct')
           AND ts > datetime('now', '-2 hours')
         ORDER BY ts ASC
    """, (agent_id,)).fetchall()
    cpu_hist, mem_hist = [], []
    for r in hist_rows:
        pt = {"ts": r["ts"], "value": r["value"]}
        if r["metric"] == "cpu_pct":
            cpu_hist.append(pt)
        elif r["metric"] == "mem_pct":
            mem_hist.append(pt)
    out["cpu_history"] = cpu_hist
    out["mem_history"] = mem_hist
    return out


@app.get("/api/servers/overview")
def api_servers_overview(_: dict = Depends(requires_auth)):
    """Overview de TODOS os servidores (classification='server') com agente.

    Usado pela aba Overview pra renderizar as abas (uma por servidor) com os
    gauges/volumes/charts de cada um. servidor local (quando presente) vem primeiro.
    """
    local_host = socket.gethostname().upper()
    servers = []

    # Servidores com agente ativo
    rows = conn.execute("""
        SELECT a.id AS agent_id, h.id AS host_id, h.hostname, h.ip, h.os, h.status
          FROM agents a
          JOIN hosts h ON h.id = a.host_id
         WHERE h.classification = 'server' AND a.revoked = 0
         ORDER BY h.hostname
    """).fetchall()
    for r in rows:
        srv = {
            "hostname": r["hostname"],
            "ip":       r["ip"],
            "os":       r["os"],
            "status":   r["status"],
            "agent_id": r["agent_id"],
            "host_id":  r["host_id"],
            "agent_present": True,
            "is_local": r["hostname"].upper() == local_host,
        }
        srv.update(_collect_server_snapshot(r["agent_id"]))
        servers.append(srv)

    # Servidores sem agente (classificados como server mas sem agente ativo)
    orphan_rows = conn.execute("""
        SELECT h.id AS host_id, h.hostname, h.ip, h.os, h.status
          FROM hosts h
         WHERE h.classification = 'server'
           AND NOT EXISTS (SELECT 1 FROM agents a WHERE a.host_id = h.id AND a.revoked = 0)
         ORDER BY h.hostname
    """).fetchall()
    for r in orphan_rows:
        servers.append({
            "hostname":      r["hostname"],
            "ip":            r["ip"],
            "os":            r["os"],
            "status":        r["status"],
            "host_id":       r["host_id"],
            "agent_present": False,
            "is_local":      r["hostname"].upper() == local_host,
        })

    # Coloca o servidor local (servidor local) primeiro, mantendo ordem alfabetica dos outros
    servers.sort(key=lambda s: (not s["is_local"], s["hostname"]))
    return {"servers": servers, "local_hostname": local_host}


@app.get("/api/local-server/overview")
def api_local_server_overview(_: dict = Depends(requires_auth)):
    """Overview rica do servidor local com gauges, volumes e historico 2h.

    Busca o agente cujo hostname bate com o do proprio servidor (socket.gethostname).
    Se nao tiver agente, retorna agent_present=False pra UI mostrar instrucao.
    """
    hostname = socket.gethostname().upper()
    out = {
        "hostname":         hostname,
        "fms_uptime_sec":   int(time.time() - _startup_ts),
        "agent_present":    False,
    }
    row = conn.execute("""
        SELECT a.id FROM agents a
        JOIN hosts h ON h.id = a.host_id
        WHERE UPPER(h.hostname) = ? AND a.revoked = 0
    """, (hostname,)).fetchone()
    if not row:
        return out
    agent_id = row["id"]
    out["agent_present"] = True
    out["agent_id"] = agent_id

    # Ultimos valores de cada metrica (ultimos 30 min)
    latest_rows = conn.execute("""
        WITH latest AS (
          SELECT metric, value, ROW_NUMBER() OVER (PARTITION BY metric ORDER BY ts DESC) AS rn
          FROM agent_metrics WHERE agent_id = ? AND ts > datetime('now', '-30 minutes')
        )
        SELECT metric, value FROM latest WHERE rn = 1
    """, (agent_id,)).fetchall()
    latest = {r["metric"]: r["value"] for r in latest_rows}
    out["latest"] = latest

    # Volumes detectados dinamicamente (disk_c_pct + disk_c_free_bytes + disk_c_total_bytes)
    volumes = []
    disk_names = set()
    for k in latest.keys():
        m = re.match(r"^disk_(.+?)_pct$", k)
        if m:
            disk_names.add(m.group(1))
    for name in sorted(disk_names):
        volumes.append({
            "name":        name.upper() + ":",
            "pct":         latest.get(f"disk_{name}_pct"),
            "free_bytes":  latest.get(f"disk_{name}_free_bytes"),
            "total_bytes": latest.get(f"disk_{name}_total_bytes"),
        })
    out["volumes"] = volumes

    # Historico 2h de CPU e memoria pra montar os mini-charts SVG
    hist_rows = conn.execute("""
        SELECT ts, metric, value FROM agent_metrics
         WHERE agent_id = ? AND metric IN ('cpu_pct', 'mem_pct')
           AND ts > datetime('now', '-2 hours')
         ORDER BY ts ASC
    """, (agent_id,)).fetchall()
    cpu_hist, mem_hist = [], []
    for r in hist_rows:
        pt = {"ts": r["ts"], "value": r["value"]}
        if r["metric"] == "cpu_pct":
            cpu_hist.append(pt)
        elif r["metric"] == "mem_pct":
            mem_hist.append(pt)
    out["cpu_history"] = cpu_hist
    out["mem_history"] = mem_hist
    return out


@app.get("/api/agents/{agent_id}/latest")
def api_agent_latest(agent_id: int, _: dict = Depends(requires_auth)):
    """Ultimo valor de TODAS as metricas de um agente - pra view de detalhe."""
    rows = conn.execute("""
        WITH latest AS (
          SELECT metric, value, ts,
                 ROW_NUMBER() OVER (PARTITION BY metric ORDER BY ts DESC) AS rn
          FROM agent_metrics
          WHERE agent_id = ? AND ts > datetime('now', '-30 minutes')
        )
        SELECT metric, value, ts FROM latest WHERE rn = 1
    """, (agent_id,)).fetchall()
    return {r["metric"]: {"value": r["value"], "ts": r["ts"]} for r in rows}


@app.post("/api/agents/{agent_id}/revoke")
def api_agent_revoke(agent_id: int, _: dict = Depends(requires_admin)):
    """Revoga um agente: ele para de poder reportar, mas o registro fica.
    Pra limpar de vez, use DELETE em vez disso.
    """
    conn.execute("UPDATE agents SET revoked = 1 WHERE id = ?", (agent_id,))
    conn.commit()
    return {"ok": True}


@app.delete("/api/agents/{agent_id}")
def api_agent_delete(agent_id: int, _: dict = Depends(requires_admin)):
    """Exclui o registro do agente. Operacao limpa:
      - Remove o agente do banco (o host permanece)
      - Se a maquina for reinstalada com o agente, faz enroll novo
        (host_id ja existe -> endpoint cria novo registro limpo)
      - Se cair num novo scan de rede, o host continua la, so nao tem
        mais agente associado
    Usado em casos como: agente ficou preso em estado estranho, maquina
    foi substituida, etc.
    """
    row = conn.execute("SELECT host_id FROM agents WHERE id = ?", (agent_id,)).fetchone()
    if not row:
        raise api_err(404, "api.err.agent_not_found")
    conn.execute("DELETE FROM agents WHERE id = ?", (agent_id,))
    conn.commit()
    log.info("Agente %d excluido (host_id=%d permanece)", agent_id, row["host_id"])
    return {"ok": True}


@app.post("/api/agents/reset_versions")
def api_agents_reset_versions(_: dict = Depends(requires_admin)):
    """Marca version=NULL em todos os agentes ativos. Util quando o admin
    reinstalou uma leva de agentes e quer forcar re-deteccao via User-Agent
    no proximo checkin. Agentes v1.6.0+ reportam a versao real imediatamente;
    agentes antigos (<= v1.5.0) ficam com NULL ate serem reinstalados.

    Nao mexe em agentes revogados.
    """
    cur = conn.execute("UPDATE agents SET version = NULL WHERE revoked = 0")
    conn.commit()
    affected = cur.rowcount
    log.info("Reset de versoes dos agentes: %d afetados", affected)
    return {"ok": True, "affected": affected}


# ============ Host detail (pagina /host/<hostname>) ============

def _host_latest_metrics(agent_id: int | None, host_id: int | None, *, agent_window_min: int = 30, wmi_window_min: int = 30) -> dict:
    """Devolve dict metric -> valor. Prefere agente; fallback pra WMI."""
    latest: dict = {}
    if agent_id is not None:
        rows = conn.execute("""
            WITH l AS (
              SELECT metric, value, ROW_NUMBER() OVER (PARTITION BY metric ORDER BY ts DESC) AS rn
              FROM agent_metrics WHERE agent_id = ? AND ts > datetime('now', ?)
            )
            SELECT metric, value FROM l WHERE rn = 1
        """, (agent_id, f"-{agent_window_min} minutes")).fetchall()
        latest.update({r["metric"]: r["value"] for r in rows})
    if host_id is not None and not latest:
        # fallback via check_results (coletor WMI remoto grava la)
        rows = conn.execute("""
            SELECT cr.value_text AS metric, cr.value_num AS value
              FROM check_results cr JOIN checks c ON c.id = cr.check_id
             WHERE c.host_id = ? AND c.kind = 'wmi'
               AND cr.ts > datetime('now', ?)
             ORDER BY cr.ts DESC
        """, (host_id, f"-{wmi_window_min} minutes")).fetchall()
        for r in rows:
            m = r["metric"]
            if m and m not in latest:
                latest[m] = r["value"]
    return latest


def _host_volumes_from_latest(latest: dict) -> list:
    volumes = []
    disk_names = set()
    for k in latest.keys():
        m = re.match(r"^disk_(.+?)_pct$", k)
        if m:
            disk_names.add(m.group(1))
    for name in sorted(disk_names):
        volumes.append({
            "name":        name.upper() + ":",
            "pct":         latest.get(f"disk_{name}_pct"),
            "free_bytes":  latest.get(f"disk_{name}_free_bytes"),
            "total_bytes": latest.get(f"disk_{name}_total_bytes"),
        })
    return volumes


@app.get("/api/host/{hostname}/crash_analysis")
def api_host_crash_analysis(hostname: str, _: dict = Depends(requires_auth)):
    """Diagnostico do ULTIMO travamento detectado no host.

    Detecta travamento por GAP no checkin do agente (> 5 min entre
    agent_metrics consecutivos). Pra cada travamento encontrado, retorna:
      - crash_at:         ultimo ts reportado antes do gap
      - recovered_at:     primeiro ts depois do gap
      - gap_duration_sec: duracao do downtime
      - metrics_before:   cpu_pct, mem_pct, disk_*_pct nos 10 min antes
      - procs_snapshot:   top-10 processos no ultimo snapshot antes do crash
      - winlog_events:    eventos do Windows Event Log proximos ao crash
                          (-30min / +30min do gap), focando em crit/warn
                          (BSOD, Kernel-Power, BugCheck etc)
    """
    row = conn.execute(
        "SELECT id FROM hosts WHERE UPPER(hostname) = UPPER(?)",
        (hostname,),
    ).fetchone()
    if not row:
        raise api_err(404, "api.err.host_not_found")
    host_id = row["id"]
    agent_ids_rows = conn.execute(
        "SELECT id FROM agents WHERE host_id = ? ORDER BY id DESC", (host_id,)
    ).fetchall()
    agent_ids = [r["id"] for r in agent_ids_rows]
    if not agent_ids:
        return {"has_crash": False, "reason": "host sem agente"}

    placeholders = ",".join("?" * len(agent_ids))

    # Procura o GAP mais recente > 5 min em agent_metrics do host.
    # Janela de busca: ultimos 30 dias (nao limita por linhas - um host com
    # agente que reporta de 1 em 1 min geraria 43200 linhas/mes, e queremos
    # pegar travamentos mesmo que o host tenha pouco historico recente).
    ts_rows = conn.execute(
        f"""SELECT DISTINCT ts FROM agent_metrics
            WHERE agent_id IN ({placeholders})
              AND ts > datetime('now', '-30 days')
            ORDER BY ts DESC""",
        tuple(agent_ids),
    ).fetchall()
    total_points = len(ts_rows)

    crash_at = None
    recovered_at = None
    prev_ts = None
    biggest_gap_sec = 0
    biggest_gap_at = None
    for r in ts_rows:
        ts_str = str(r["ts"]).replace("T", " ").split(".")[0]
        try:
            ts_dt = datetime.strptime(ts_str, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            continue
        if prev_ts is not None:
            gap_sec = (prev_ts - ts_dt).total_seconds()
            if gap_sec > biggest_gap_sec:
                biggest_gap_sec = gap_sec
                biggest_gap_at = (ts_dt, prev_ts)
            if gap_sec > 300 and crash_at is None:  # > 5 min = travamento
                crash_at = ts_dt
                recovered_at = prev_ts
                # Nao da break - continua pra calcular o maior gap de referencia
        prev_ts = ts_dt

    if not crash_at:
        # Retorna info util pro admin entender porque nao detectou.
        # Mensagem localizada pro idioma do request atual (_REQ_LANG via middleware).
        lang = _REQ_LANG.get()
        if total_points == 0:
            reason = _i18n.t(lang, "api.crash.reason.no_metrics")
        elif total_points < 5:
            reason = _i18n.t(lang, "api.crash.reason.few_metrics", n=total_points)
        elif biggest_gap_sec > 0:
            gap_min = int(biggest_gap_sec / 60)
            reason = _i18n.t(lang, "api.crash.reason.gap_below_threshold",
                             min=gap_min, n=total_points)
        else:
            reason = _i18n.t(lang, "api.crash.reason.no_gap")
        return {
            "has_crash": False,
            "reason": reason,
            "points_analyzed": total_points,
            "biggest_gap_sec": int(biggest_gap_sec),
        }

    gap_sec = int((recovered_at - crash_at).total_seconds())
    crash_at_iso = crash_at.strftime("%Y-%m-%d %H:%M:%S")
    recovered_at_iso = recovered_at.strftime("%Y-%m-%d %H:%M:%S")

    # Metricas dos 10 min ANTES do crash
    before_start = (crash_at - timedelta(minutes=10)).strftime("%Y-%m-%d %H:%M:%S")
    metrics_rows = conn.execute(
        f"""SELECT ts, metric, value FROM agent_metrics
            WHERE agent_id IN ({placeholders})
              AND ts BETWEEN ? AND ?
              AND metric IN ('cpu_pct','mem_pct')
            ORDER BY ts""",
        tuple(agent_ids) + (before_start, crash_at_iso),
    ).fetchall()
    metrics_series = {"cpu_pct": [], "mem_pct": []}
    for r in metrics_rows:
        if r["metric"] in metrics_series:
            metrics_series[r["metric"]].append({"ts": r["ts"], "value": r["value"]})

    # Pico (ultimo valor) e media nos 10 min antes
    def _summary(points):
        if not points:
            return None
        vals = [p["value"] for p in points if p["value"] is not None]
        if not vals:
            return None
        return {
            "last": vals[-1],
            "max":  max(vals),
            "avg":  round(sum(vals) / len(vals), 1),
            "n":    len(vals),
        }
    metrics_before = {
        "cpu_pct":  _summary(metrics_series["cpu_pct"]),
        "mem_pct":  _summary(metrics_series["mem_pct"]),
    }

    # Disco no instante do crash (pega o mais recente de cada disk_*_pct antes do gap)
    disk_rows = conn.execute(
        f"""SELECT metric, value, ts FROM agent_metrics
            WHERE agent_id IN ({placeholders})
              AND ts <= ?
              AND metric LIKE 'disk_%_pct'
              AND ts > ?
            ORDER BY ts DESC""",
        tuple(agent_ids) + (crash_at_iso, before_start),
    ).fetchall()
    disks_before = {}
    for r in disk_rows:
        if r["metric"] not in disks_before:
            disks_before[r["metric"]] = r["value"]

    # Ultimo snapshot de procs ANTES do crash
    proc_row = conn.execute(
        f"""SELECT ts, message FROM agent_events
            WHERE agent_id IN ({placeholders})
              AND source = 'procs_snapshot'
              AND ts <= ?
            ORDER BY ts DESC LIMIT 1""",
        tuple(agent_ids) + (crash_at_iso,),
    ).fetchone()
    procs_snapshot = None
    procs_snapshot_ts = None
    if proc_row:
        try:
            procs_snapshot = json.loads(proc_row["message"])
            procs_snapshot_ts = proc_row["ts"]
        except Exception:
            pass

    # Eventos do Windows Event Log numa janela de +/- 30 min do crash
    window_start = (crash_at - timedelta(minutes=30)).strftime("%Y-%m-%d %H:%M:%S")
    window_end   = (recovered_at + timedelta(minutes=30)).strftime("%Y-%m-%d %H:%M:%S")
    winlog_rows = conn.execute(
        f"""SELECT ts, severity, source, message FROM agent_events
            WHERE agent_id IN ({placeholders})
              AND source LIKE 'winlog_%'
              AND ts BETWEEN ? AND ?
            ORDER BY ts""",
        tuple(agent_ids) + (window_start, window_end),
    ).fetchall()
    winlog_events = [dict(r) for r in winlog_rows]

    return {
        "has_crash":        True,
        "crash_at":         crash_at_iso,
        "recovered_at":     recovered_at_iso,
        "gap_duration_sec": gap_sec,
        "metrics_before":   metrics_before,
        "disks_before":     disks_before,
        "procs_snapshot_ts": procs_snapshot_ts,
        "procs_snapshot":   procs_snapshot,
        "winlog_events":    winlog_events,
        "winlog_count":     len(winlog_events),
    }


@app.get("/api/host/{hostname}/events")
def api_host_events(hostname: str,
                    limit: int = 100,
                    offset: int = 0,
                    severity: str = "",
                    _: dict = Depends(requires_auth)):
    """Historico de eventos de um host especifico (agent_events).

    - limit:    quantos eventos retornar (max 500)
    - offset:   paginacao - pula os N mais recentes
    - severity: filtro opcional (info/warn/crit/ok)

    Eventos sao mantidos no banco por `retention_events_days` (default 180
    dias) e expurgados pelo loop de retention. Ordem: mais recente primeiro.
    """
    limit = max(1, min(500, int(limit)))
    offset = max(0, int(offset))
    row = conn.execute(
        "SELECT id FROM hosts WHERE UPPER(hostname) = UPPER(?)",
        (hostname,),
    ).fetchone()
    if not row:
        raise api_err(404, "api.err.host_not_found")
    host_id = row["id"]
    # Pega todos os agentes desse host (incluindo revogados - preserva historico
    # quando o agente foi reinstalado e trocou de id).
    agent_ids_rows = conn.execute(
        "SELECT id FROM agents WHERE host_id = ?", (host_id,)
    ).fetchall()
    agent_ids = [r["id"] for r in agent_ids_rows]
    if not agent_ids:
        return {"total": 0, "events": [], "severities": {}}

    placeholders = ",".join("?" * len(agent_ids))
    where = f"agent_id IN ({placeholders}) AND source != 'procs_snapshot'"
    params = list(agent_ids)
    if severity in ("info", "warn", "crit", "ok"):
        where += " AND severity = ?"
        params.append(severity)

    total = conn.execute(
        f"SELECT COUNT(*) AS n FROM agent_events WHERE {where}",
        tuple(params),
    ).fetchone()["n"]

    # Contagem por severidade (ultimos 30 dias) pra UI mostrar contadores
    sev_rows = conn.execute(
        f"""SELECT severity, COUNT(*) AS n FROM agent_events
            WHERE agent_id IN ({placeholders})
              AND source != 'procs_snapshot'
              AND ts > datetime('now', '-30 days')
            GROUP BY severity""",
        tuple(agent_ids),
    ).fetchall()
    severities = {r["severity"] or "info": r["n"] for r in sev_rows}

    events_rows = conn.execute(
        f"""SELECT ts, severity, source, message FROM agent_events
            WHERE {where}
            ORDER BY ts DESC LIMIT ? OFFSET ?""",
        tuple(params + [limit, offset]),
    ).fetchall()
    return {
        "total":      total,
        "severities": severities,
        "events":     [dict(r) for r in events_rows],
        "limit":      limit,
        "offset":     offset,
    }


@app.get("/api/host/{hostname}/overview")
def api_host_overview(hostname: str, _: dict = Depends(requires_auth)):
    """Overview consolidada de um host: latest + volumes + info tecnica + processos top-10."""
    row = conn.execute(
        "SELECT * FROM hosts WHERE UPPER(hostname) = UPPER(?)",
        (hostname,),
    ).fetchone()
    if not row:
        raise api_err(404, "api.err.host_not_found")
    host = dict(row)
    agent_row = conn.execute(
        "SELECT id, version, enrolled_at, last_checkin FROM agents WHERE host_id = ? AND revoked = 0",
        (host["id"],),
    ).fetchone()
    agent = dict(agent_row) if agent_row else None
    agent_id = agent["id"] if agent else None

    latest = _host_latest_metrics(agent_id, host["id"])
    volumes = _host_volumes_from_latest(latest)

    # Determina a origem/estado:
    #   agent  -> tem agente E enviou metrica recente
    #   wmi    -> sem agente ou agente silencioso, mas WMI respondeu
    #   ping   -> impressora respondendo ping (ping_loop ou /ping on-demand)
    #   offline-> nenhum dado recente
    #
    # Dispositivos de rede (printer, switch, firewall, AP, NAS, camera, voip,
    # smartphone, router, iot) nao tem agente nem WMI. O estado vem direto de
    # hosts.status, atualizado pelo ping_loop a cada 5min e pelo botao
    # /api/hosts/{id}/ping on-demand.
    source = "offline"
    offline_for_sec = None
    if host.get("classification") in scanner.NETWORK_DEVICE_CLASSES:
        if host.get("status") == "online":
            source = "ping"
        else:
            source = "offline"
            # offline_for_sec baseado em last_seen (ultimo ping bem-sucedido)
            last_ts = host.get("last_seen")
            if last_ts:
                try:
                    t = datetime.fromisoformat(str(last_ts).replace(" ", "T").replace("Z", ""))
                    offline_for_sec = max(0, int((datetime.utcnow() - t).total_seconds()))
                except Exception:
                    offline_for_sec = None
    elif agent_id is not None and latest and any(k in latest for k in ("cpu_pct", "mem_pct")):
        source = "agent"
    elif host["id"] is not None and latest:
        source = "wmi"
    else:
        # calcula ha quanto tempo sumiu
        last_ts = agent["last_checkin"] if agent else host.get("last_seen")
        if last_ts:
            try:
                t = datetime.fromisoformat(str(last_ts).replace(" ", "T").replace("Z", ""))
                offline_for_sec = max(0, int((datetime.utcnow() - t).total_seconds()))
            except Exception:
                offline_for_sec = None

    # uptime_since (data de boot efetivo)
    #
    # IMPORTANTE: todo timestamp no banco (ts) eh gravado via now_iso() que
    # retorna datetime.utcnow() - entao fazemos todo calculo em UTC e so
    # convertemos pra local time do servidor na formatacao final.
    #
    # Historico:
    # - v1.10.4 tentou usar datetime.now() no calculo e gerou uptime NEGATIVO
    #   (ex: -41min) em servidor com local != UTC, pois gap_boot parseado do
    #   banco esta em UTC mas now() estava em local.
    # - Windows 11 Fast Startup: ao "desligar", o kernel faz hibernate parcial.
    #   psutil.boot_time() nao reseta -> uptime_sec acumula por dias.
    #   Workaround: detecta GAP no agent_metrics (> 10 min sem reportar =
    #   maquina estava off/sleep).
    uptime_since = None
    uptime_source = None  # "kernel" | "detected_gap"
    up = latest.get("uptime_sec")

    # Offset UTC->local do servidor pra converter so no final da formatacao.
    # (datetime.now() - datetime.utcnow()) da o offset como timedelta;
    # funciona independente do TZ configurado no Windows.
    try:
        _utc_to_local = datetime.now() - datetime.utcnow()
    except Exception:
        _utc_to_local = timedelta(0)

    # Procura gap recente no agent_metrics (ts em UTC).
    gap_boot_utc = None
    if agent_id is not None:
        try:
            ts_rows = conn.execute("""
                SELECT ts FROM agent_metrics
                WHERE agent_id = ? AND metric = 'uptime_sec'
                ORDER BY ts DESC LIMIT 200
            """, (agent_id,)).fetchall()
            prev_ts = None
            for r in ts_rows:
                ts_str = str(r["ts"]).replace("T", " ").split(".")[0]
                try:
                    ts_dt = datetime.strptime(ts_str, "%Y-%m-%d %H:%M:%S")
                except ValueError:
                    continue
                if prev_ts is not None:
                    gap_sec = (prev_ts - ts_dt).total_seconds()
                    if gap_sec > 600:  # 10 min sem reportar = off/sleep
                        gap_boot_utc = prev_ts
                        break
                prev_ts = ts_dt
        except Exception:
            pass

    # Validacao sanity: se o calculo daria uptime NEGATIVO (caso de clock skew
    # ou erro de timezone), descarta o gap_boot e cai no fallback do kernel.
    if gap_boot_utc is not None:
        delta_sec = (datetime.utcnow() - gap_boot_utc).total_seconds()
        if delta_sec < 0:
            log.warning("gap_boot_utc no futuro (%ss) - ignorando, caindo no "
                        "uptime_sec do kernel. Pode ser clock skew.", int(delta_sec))
            gap_boot_utc = None

    # HEURISTICA Fast-Startup (v1.1.5): o psutil.boot_time() do Windows com
    # Fast Startup habilitado NAO reseta no shutdown normal - aparenta ter uptime
    # de dias mesmo apos a maquina ser desligada e ligada de novo. Se nao achamos
    # gap no historico (ex: agent recem-instalado, primeiro checkin) mas o kernel
    # afirma uptime > 1h, comparamos com enrolled_at do agent + com o PRIMEIRO
    # ts do agent_metrics. Se ambos indicam que o agent nunca reportou tao longe
    # no passado, o kernel esta mentindo - usamos o inicio dos dados do agent
    # como boot_time efetivo.
    if gap_boot_utc is None and up is not None and up > 3600:
        kernel_boot_utc = datetime.utcnow() - timedelta(seconds=int(up))
        constraint_utc = None  # timestamp que limita o boot superior
        if agent is not None and agent.get("enrolled_at"):
            try:
                en = str(agent["enrolled_at"]).replace("T", " ").split(".")[0]
                enrolled_utc = datetime.strptime(en, "%Y-%m-%d %H:%M:%S")
                constraint_utc = enrolled_utc
            except Exception:
                pass
        # Primeira metrica do agent - define o maximo anterior possivel
        if agent_id is not None:
            try:
                first_row = conn.execute(
                    "SELECT MIN(ts) AS t FROM agent_metrics WHERE agent_id = ?",
                    (agent_id,),
                ).fetchone()
                if first_row and first_row["t"]:
                    fs = str(first_row["t"]).replace("T", " ").split(".")[0]
                    first_metric_utc = datetime.strptime(fs, "%Y-%m-%d %H:%M:%S")
                    # Pega o MAIS ANTIGO entre enrolled_at e primeira metrica
                    # (o agent so pode conhecer o host a partir dai)
                    if constraint_utc is None or first_metric_utc < constraint_utc:
                        constraint_utc = first_metric_utc
            except Exception:
                pass
        # Se o kernel afirma boot ANTES do agent existir, Fast Startup detectado.
        # Usa a metrica mais antiga que temos (constraint) como boot efetivo.
        if constraint_utc is not None and kernel_boot_utc < constraint_utc:
            # Da uma margem de 2 min pra evitar falso positivo quando o enrolled
            # e o boot sao praticamente simultaneos.
            if (constraint_utc - kernel_boot_utc).total_seconds() > 120:
                log.debug("Fast Startup detectado em %s: kernel_boot=%s < "
                          "constraint=%s. Usando constraint como boot efetivo.",
                          host.get("hostname"),
                          kernel_boot_utc.strftime("%Y-%m-%d %H:%M"),
                          constraint_utc.strftime("%Y-%m-%d %H:%M"))
                gap_boot_utc = constraint_utc

    if gap_boot_utc is not None:
        boot_local = gap_boot_utc + _utc_to_local
        uptime_since = boot_local.strftime("%d/%m %H:%M")
        uptime_source = "detected_gap"
    elif up is not None:
        try:
            # Calculo em UTC + conversao pra local SO no final (strftime)
            boot_utc = datetime.utcnow() - timedelta(seconds=int(up))
            boot_local = boot_utc + _utc_to_local
            uptime_since = boot_local.strftime("%d/%m %H:%M")
            uptime_source = "kernel"
        except Exception:
            pass

    # Top 10 processos (agente envia via POST /procs e gravamos em agent_events
    # com source='procs_snapshot' e message=JSON serializado)
    top_procs = []
    if agent_id is not None:
        pr = conn.execute("""
            SELECT message FROM agent_events
             WHERE agent_id = ? AND source = 'procs_snapshot'
             ORDER BY ts DESC LIMIT 1
        """, (agent_id,)).fetchone()
        if pr and pr["message"]:
            try:
                top_procs = json.loads(pr["message"])[:10]
            except Exception:
                top_procs = []

    # ultima atualizacao
    updated_at = None
    if agent and agent["last_checkin"]:
        updated_at = agent["last_checkin"]
    elif host.get("last_seen"):
        updated_at = host["last_seen"]

    # Info tecnica (campos do host).
    # Fallback: se mem_total_bytes nao estiver no hosts (agente antigo nao
    # enviou hwinfo ainda), pega do ultimo agent_metrics - o agente desde
    # v0.1.6 ja envia esse campo em todo checkin de metricas.
    mem_total = host.get("mem_total_bytes") or latest.get("mem_total_bytes")
    info = {
        "ip":                host.get("ip"),
        "mac":               host.get("mac"),
        "mac_vendor":        host.get("mac_vendor"),
        "os":                host.get("os"),
        "ou":                host.get("ou"),
        "domain":            host.get("domain"),
        "classification":    host.get("classification"),
        "first_seen":        host.get("first_seen"),
        "last_seen":         host.get("last_seen"),
        "manufacturer":      host.get("manufacturer"),
        "model":             host.get("model"),
        "cpu_model":         host.get("cpu_model"),
        "cpu_cores":         host.get("cpu_cores"),
        "cpu_threads":       host.get("cpu_threads"),
        "mem_total_bytes":   mem_total,
    }

    # Sessoes ativas (quem esta logado no host).
    # null = agente antigo (nunca enviou /session) vs [] = agente novo que
    # reportou lista vazia (ninguem logado agora). A UI distingue os dois.
    logged_users = None
    if host.get("logged_users") is not None:
        try:
            logged_users = json.loads(host["logged_users"]) or []
        except Exception:
            logged_users = []

    return {
        "hostname":         host["hostname"],
        "host_id":          host["id"],
        "source":           source,
        "updated_at":       updated_at,
        "uptime_since":     uptime_since,
        "uptime_source":    uptime_source,  # "kernel" (boot_time real) ou
                                            # "detected_gap" (volta apos off/sleep)
        "uptime_sec_effective": (
            # Calculo em UTC - consistente com ts do banco. max(0, ...) pra
            # evitar valor negativo em caso de skew.
            max(0, int((datetime.utcnow() - gap_boot_utc).total_seconds()))
            if gap_boot_utc is not None
            else (int(up) if up is not None else None)
        ),
        "offline_for_sec":  offline_for_sec,
        "latest":           latest,
        "volumes":          volumes,
        "agent":            agent,
        "top_procs":        top_procs,
        "info":             info,
        "sessions":         logged_users,
        "sessions_at":      host.get("logged_users_at"),
    }


@app.get("/api/host/{hostname}/history")
def api_host_history(
    hostname: str,
    metric: str = "cpu_pct",
    hours: int = 2,
    _: dict = Depends(requires_auth),
):
    """Historico de uma metrica (cpu_pct, mem_pct, disk_c_pct etc).

    Prefere agente; se nao houver, usa coletor WMI (check_results).
    hours limitado a 7d (168h).
    """
    hours = max(1, min(int(hours), 168))
    row = conn.execute(
        "SELECT id FROM hosts WHERE UPPER(hostname) = UPPER(?)",
        (hostname,),
    ).fetchone()
    if not row:
        raise api_err(404, "api.err.host_not_found")
    host_id = row["id"]
    agent_row = conn.execute(
        "SELECT id FROM agents WHERE host_id = ? AND revoked = 0", (host_id,)
    ).fetchone()

    pts = []
    if agent_row:
        rows = conn.execute("""
            SELECT ts, value FROM agent_metrics
             WHERE agent_id = ? AND metric = ?
               AND ts > datetime('now', ?)
             ORDER BY ts ASC LIMIT 2000
        """, (agent_row["id"], metric, f"-{hours} hours")).fetchall()
        pts = [{"ts": r["ts"], "value": r["value"]} for r in rows]

    if not pts:
        # fallback WMI (check_results guarda metric no value_text)
        rows = conn.execute("""
            SELECT cr.ts, cr.value_num AS value
              FROM check_results cr JOIN checks c ON c.id = cr.check_id
             WHERE c.host_id = ? AND c.kind = 'wmi'
               AND cr.value_text = ?
               AND cr.ts > datetime('now', ?)
             ORDER BY cr.ts ASC LIMIT 2000
        """, (host_id, metric, f"-{hours} hours")).fetchall()
        pts = [{"ts": r["ts"], "value": r["value"]} for r in rows]

    return pts


@app.get("/api/hosts/list")
def api_hosts_list(
    request: Request,
    _: dict = Depends(requires_auth),
):
    """Lista ordenada de hostnames do contexto atual (pra navegacao com setas).

    Filtros via querystring:
      class=server|workstation|unknown
      status=online|offline
      q=<substring hostname/ip>
    Retorna: {hosts:[hostname1, hostname2, ...], label:'Administracao', count:N}
    """
    cls = request.query_params.get("class", "").strip()
    st  = request.query_params.get("status", "").strip()
    q   = request.query_params.get("q", "").strip().lower()

    conds = []
    args = []
    if cls:
        conds.append("classification = ?"); args.append(cls)
    if st:
        conds.append("status = ?"); args.append(st)
    if q:
        conds.append("(LOWER(hostname) LIKE ? OR ip LIKE ?)")
        args.append(f"%{q}%"); args.append(f"%{q}%")
    where = ("WHERE " + " AND ".join(conds)) if conds else ""
    rows = conn.execute(
        f"SELECT hostname FROM hosts {where} ORDER BY hostname COLLATE NOCASE",
        tuple(args),
    ).fetchall()

    # Label curtinho pra UI
    parts = []
    if cls:
        parts.append({"server":"Servidores", "workstation":"Estacoes", "unknown":"Desconhecidos"}.get(cls, cls.title()))
    if st:
        parts.append(st.title())
    if q:
        parts.append(f'busca "{q}"')
    label = " &middot; ".join(parts) if parts else "Todos os hosts"

    return {
        "hosts": [r["hostname"] for r in rows],
        "label": label,
        "count": len(rows),
    }


# ============ Overview aggregate ============

@app.get("/api/overview")
def api_overview(_: dict = Depends(requires_auth)):
    hosts = conn.execute("SELECT classification, status FROM hosts").fetchall()
    total = len(hosts)
    online = sum(1 for h in hosts if h["status"] == "online")
    servers = sum(1 for h in hosts if h["classification"] == "server")
    workstations = sum(1 for h in hosts if h["classification"] == "workstation")
    printers = sum(1 for h in hosts if h["classification"] == "printer")
    # Breakdown por classificacao - util pro resumo detalhado na UI
    by_class: dict = {}
    for h in hosts:
        c = h["classification"] or "unknown"
        by_class[c] = by_class.get(c, 0) + 1
    agents_active = conn.execute(
        "SELECT COUNT(*) AS c FROM agents WHERE revoked = 0"
    ).fetchone()["c"]
    # Hosts com atencao - thresholds alinhados com o GAUGE da pagina do host:
    #   >= 85% = gauge VERMELHO (err) -> entra em "atencao"
    #   CPU >= 85%
    #   RAM >= 85%
    #   Disco >= 85%
    #   Status offline (ultimos 7 dias)
    # Antes (v1.12.6-8) RAM/disco usavam 90% - inconsistente com o gauge
    # que ja ficava vermelho em 85%. Agora alinhado.
    #
    # Fonte da metrica:
    # - Agentes via agent_metrics (ultimo valor por hostname+metric nos
    #   ultimos 30 min, filtrando agentes NAO revogados)
    # - WMI remoto via check_results (ultimos 30 min, so ativo quando ha
    #   credencial WMI cadastrada no painel)
    # Se os dois tem valor, o do agente ganha (mais recente e sem gap de
    # ciclo).
    # Thresholds alinhados com o gauge visual do host (var(--err) em >= 85%)
    CPU_THRESHOLD   = 85
    MEM_THRESHOLD   = 85
    DISK_THRESHOLD  = 85

    offenders = {}  # hostname -> list[str] (razoes)

    # 1) Agent metrics - ultimo valor por hostname+metric
    agent_rows = conn.execute("""
        WITH latest AS (
          SELECT h.hostname, am.metric, am.value,
                 ROW_NUMBER() OVER (PARTITION BY h.hostname, am.metric
                                    ORDER BY am.ts DESC) AS rn
            FROM agent_metrics am
            JOIN agents a ON a.id = am.agent_id AND a.revoked = 0
            JOIN hosts h  ON h.id = a.host_id
           WHERE am.ts > datetime('now', '-30 minutes')
        )
        SELECT hostname, metric, value FROM latest WHERE rn = 1
    """).fetchall()
    for r in agent_rows:
        v = r["value"]
        m = r["metric"] or ""
        host = r["hostname"]
        if v is None:
            continue
        if m == "cpu_pct" and v >= CPU_THRESHOLD:
            offenders.setdefault(host, []).append(f"CPU a {v:.0f}%")
        elif m == "mem_pct" and v >= MEM_THRESHOLD:
            offenders.setdefault(host, []).append(f"RAM a {v:.0f}%")
        elif m.startswith("disk_") and m.endswith("_pct") and v >= DISK_THRESHOLD:
            # Extrai "C" de "disk_c_pct" ou similar
            disk_name = m[5:-4].upper()
            offenders.setdefault(host, []).append(f"Disco {disk_name}: {v:.0f}%")

    # 2) WMI remoto (check_results) - evita duplicar se o agente ja reportou
    wmi_rows = conn.execute("""
        SELECT h.hostname, cr.value_num, cr.value_text
          FROM hosts h
          JOIN checks c ON c.host_id = h.id AND c.kind = 'wmi'
          JOIN check_results cr ON cr.check_id = c.id
         WHERE cr.ts > datetime('now', '-30 minutes')
    """).fetchall()
    for r in wmi_rows:
        v = r["value_num"]
        m = r["value_text"] or ""
        host = r["hostname"]
        if v is None:
            continue
        # Evita duplicar razao se o agente ja reportou pra essa mesma metrica
        existing_reasons = offenders.get(host, [])
        if m == "cpu_pct" and v >= CPU_THRESHOLD:
            if not any(r.startswith("CPU a ") for r in existing_reasons):
                offenders.setdefault(host, []).append(f"CPU a {v:.0f}%")
        elif m == "mem_pct" and v >= MEM_THRESHOLD:
            if not any(r.startswith("RAM a ") for r in existing_reasons):
                offenders.setdefault(host, []).append(f"RAM a {v:.0f}%")
        elif m.startswith("disk_") and v >= DISK_THRESHOLD:
            disk_name = m[5:-4].upper() if m.endswith("_pct") else m[5:]
            if not any(r.startswith(f"Disco {disk_name}:") for r in existing_reasons):
                offenders.setdefault(host, []).append(f"Disco {disk_name}: {v:.0f}%")

    # 3) Hosts offline (independente de agente/WMI)
    offline_hosts = conn.execute(
        """SELECT hostname, ip FROM hosts WHERE status = 'offline'
           AND last_seen > datetime('now', '-7 days') LIMIT 20"""
    ).fetchall()
    for row in offline_hosts:
        offenders.setdefault(row["hostname"], []).append("offline")

    # Monta a lista final, ordenando por severidade (offline + muitos
    # problemas primeiro) e limita a 20 hosts
    attention = []
    for name, reasons in offenders.items():
        ip_row = conn.execute("SELECT ip FROM hosts WHERE hostname = ?", (name,)).fetchone()
        attention.append({
            "hostname": name,
            "ip":       ip_row["ip"] if ip_row else "",
            "reasons":  reasons,
        })
    # Ordena: quem tem mais problemas primeiro, offline ja conta como alta prioridade
    def _sort_key(item):
        rs = item["reasons"]
        has_offline = any(r == "offline" for r in rs)
        return (-len(rs), 0 if has_offline else 1, item["hostname"].lower())
    attention.sort(key=_sort_key)

    # Ultimas mudancas (eventos agente + mudancas de status simuladas)
    last_events = conn.execute(
        """SELECT ae.ts, ae.severity, ae.message, h.hostname
           FROM agent_events ae
           JOIN agents a ON a.id = ae.agent_id
           JOIN hosts h ON h.id = a.host_id
           ORDER BY ae.ts DESC LIMIT 20"""
    ).fetchall()

    # Outros dispositivos (tudo que nao for server/workstation/printer/unknown)
    other_classes = set(by_class) - {"server", "workstation", "printer", "unknown"}
    others = sum(by_class[c] for c in other_classes)

    return {
        "hosts_total":    total,
        "hosts_online":   online,
        "hosts_offline":  total - online,
        "servers":        servers,
        "workstations":   workstations,
        "printers":       printers,
        "others":         others,
        "by_class":       by_class,
        "agents_active":  agents_active,
        "attention":      attention[:20],
        "last_events":    [dict(r) for r in last_events],
    }


# ============ Config ============

@app.get("/api/config")
def api_config_get(_: dict = Depends(requires_admin)):
    rows = conn.execute("SELECT key, value FROM config").fetchall()
    return {r["key"]: r["value"] for r in rows}


@app.patch("/api/config/{key}")
async def api_config_set(key: str, request: Request, _: dict = Depends(requires_admin)):
    body = await request.json()
    database.set_config(conn, key, str(body.get("value", "")))
    return {"ok": True}


# ============ Users ============

@app.get("/api/users")
def api_users_list(_: dict = Depends(requires_admin)):
    rows = conn.execute("SELECT id, username, role, created_at FROM users ORDER BY username").fetchall()
    return [dict(r) for r in rows]


@app.post("/api/users")
async def api_users_create(request: Request, _: dict = Depends(requires_admin)):
    body = await request.json()
    username = body.get("username", "").strip()
    password = body.get("password", "")
    role = body.get("role", "viewer")
    if len(username) < 3 or len(password) < 6:
        raise api_err(400, "api.err.user_pwd_min")
    if role not in ("admin", "viewer"):
        raise api_err(400, "api.err.role_must_be")
    conn.execute(
        "INSERT INTO users(username, password_hash, role, created_at) VALUES (?, ?, ?, ?)",
        (username, hash_password(password), role, now_iso()),
    )
    conn.commit()
    return {"ok": True}


# ============ Download ============

def _find_agent_source_py() -> "Path | None":
    """Localiza o agent.py de origem.

    Prioridade:
      1) {app}/agent_src/agent.py (instalador v1.9.0+ coloca aqui)
      2) ../agent/agent.py (layout do desenvolvimento, sem instalar)
    """
    candidates = [
        HERE / "agent_src" / "agent.py",
        HERE.parent / "agent" / "agent.py",
    ]
    for p in candidates:
        if p.exists():
            return p
    return None


def _find_agent_requirements() -> "Path | None":
    """Localiza requirements.txt do agente (mesmo esquema do agent.py)."""
    candidates = [
        HERE / "agent_src" / "requirements.txt",
        HERE.parent / "agente" / "requirements.txt",
    ]
    for p in candidates:
        if p.exists():
            return p
    return None


def _agent_version_from_source() -> str:
    """Extrai VERSION = "x.y.z" do agent.py. Fallback na VERSION do servidor."""
    agent_py = _find_agent_source_py()
    if agent_py:
        try:
            for line in agent_py.read_text(encoding="utf-8").splitlines():
                m = re.match(r'\s*VERSION\s*=\s*["\']([0-9]+\.[0-9]+\.[0-9]+)', line)
                if m:
                    return m.group(1)
        except Exception:
            pass
    return VERSION


# Templates dos BATs que vao dentro do ZIP do agente. Sao strings de modo que
# o servidor consegue substituir {SERVER_URL} na hora do download, apontando
# pro endereco onde o proprio servidor esta sendo acessado.

_INSTALL_BAT_TEMPLATE = r"""@echo off
REM ============================================================================
REM  Fms247 Agent - Instalador generico (v1.9.0+)
REM
REM  Fluxo:
REM   1) Verifica se Python 3.11+ esta disponivel
REM   2) Cria venv em C:\ProgramData\Fms247\Agent\venv
REM   3) Instala requirements nela
REM   4) Registra servico Windows Fms247-Agent via NSSM
REM   5) Inicia o servico
REM
REM  Rode como ADMINISTRADOR.
REM ============================================================================
setlocal EnableDelayedExpansion
set "INSTALL_DIR=C:\ProgramData\Fms247\Agent"
set "SERVICE_NAME=Fms247-Agent"
set "SERVER_URL=__SERVER_URL__"
set "SCRIPT_DIR=%~dp0"

echo.
echo === Fms247 Agent - Instalador ===
echo Servidor: %SERVER_URL%
echo Pasta destino: %INSTALL_DIR%
echo.

REM ----- Passo 1: Python (robusto ao alias da Microsoft Store) -----
REM
REM  Windows 10/11 vem com um "alias" em %LocalAppData%\Microsoft\WindowsApps\
REM  python.exe que abre a Store se Python nao estiver instalado. Esse alias
REM  responde a comandos simples (`python -c "import sys; print(1)"`) porem
REM  explode em operacoes que precisam do runtime real (`python -m venv`).
REM
REM  Estrategia de deteccao, do mais confiavel pro menos:
REM   1) py launcher (sempre executavel real, nunca alias)
REM   2) Caminhos de instalacao padrao (Program Files, Python314, etc)
REM   3) 'where python' do PATH, descartando qualquer WindowsApps
REM  No fim, valida com `python -m venv --help` antes de confiar.
REM
set "PYTHON_EXE="

REM --- 1) py launcher ---
where py >nul 2>&1
if not errorlevel 1 (
  for /f "delims=" %%P in ('py -3 -c "import sys; print(sys.executable)" 2^>nul') do set "PYTHON_EXE=%%P"
)
if defined PYTHON_EXE goto :python_validate

REM --- 2) Caminhos conhecidos ---
for %%V in (3.14 314 3.13 313 3.12 312 3.11 311) do (
  if not defined PYTHON_EXE if exist "C:\Program Files\Python%%V\python.exe"             set "PYTHON_EXE=C:\Program Files\Python%%V\python.exe"
  if not defined PYTHON_EXE if exist "C:\Python%%V\python.exe"                            set "PYTHON_EXE=C:\Python%%V\python.exe"
  if not defined PYTHON_EXE if exist "%LOCALAPPDATA%\Programs\Python\Python%%V\python.exe" set "PYTHON_EXE=%LOCALAPPDATA%\Programs\Python\Python%%V\python.exe"
)
if defined PYTHON_EXE goto :python_validate

REM --- 3) PATH, mas descartando WindowsApps alias ---
for /f "delims=" %%P in ('where python 2^>nul') do (
  if not defined PYTHON_EXE (
    echo %%P | findstr /i /c:"WindowsApps" >nul
    if errorlevel 1 set "PYTHON_EXE=%%P"
  )
)

:python_validate
if "%PYTHON_EXE%"=="" goto :python_notfound

REM Valida que eh um Python real, nao o alias disfarcado.
REM 'python -m venv --help' explode no alias com msg "Python nao foi encontrado".
"%PYTHON_EXE%" -m venv --help >nul 2>&1
if errorlevel 1 (
  echo AVISO: Python detectado em %PYTHON_EXE%
  echo         mas nao passou no teste de 'venv'. Pode ser o alias da MS Store.
  echo         Tentando outros caminhos...
  set "PYTHON_EXE="
  goto :python_notfound
)
echo Python encontrado: %PYTHON_EXE%
goto :python_ok

:python_notfound
echo.
echo ERRO: Python 3 nao encontrado nesta maquina.
echo.
echo Causa mais provavel: Windows 10/11 com "alias" da Microsoft Store
echo em vez de um Python real. O alias responde a comandos simples mas
echo falha em 'python -m venv'.
echo.
echo SOLUCAO:
echo   1) Baixe o instalador oficial em: https://www.python.org/downloads/windows/
echo      (recomendado: Python 3.11 ou superior)
echo   2) NA PRIMEIRA TELA do instalador, MARQUE:
echo        [X] Add python.exe to PATH
echo        [X] Install for all users  (opcional, exige UAC)
echo   3) Opcional: desabilite o alias da MS Store em
echo        Configuracoes - Aplicativos - Aliases de execucao do aplicativo
echo        Desative "python.exe" e "python3.exe"
echo   4) Abra um PROMPT NOVO (CMD) e rode este install.bat de novo.
echo.
pause
exit /b 1

:python_ok

REM ----- Passo 2: Para servico antigo se houver -----
sc query %SERVICE_NAME% >nul 2>&1
if %errorlevel%==0 (
  echo Parando servico existente...
  "%SCRIPT_DIR%nssm.exe" stop %SERVICE_NAME% >nul 2>&1
  sc stop %SERVICE_NAME% >nul 2>&1
  timeout /t 2 /nobreak >nul
  taskkill /F /IM python.exe /FI "WINDOWTITLE eq %SERVICE_NAME%*" >nul 2>&1
  "%SCRIPT_DIR%nssm.exe" remove %SERVICE_NAME% confirm >nul 2>&1
)

REM ----- Passo 3: Cria pastas + copia arquivos -----
if not exist "%INSTALL_DIR%" mkdir "%INSTALL_DIR%"
if not exist "%INSTALL_DIR%\logs" mkdir "%INSTALL_DIR%\logs"
copy /Y "%SCRIPT_DIR%agent.py"         "%INSTALL_DIR%\agent.py" >nul
copy /Y "%SCRIPT_DIR%requirements.txt" "%INSTALL_DIR%\requirements.txt" >nul
copy /Y "%SCRIPT_DIR%nssm.exe"         "%INSTALL_DIR%\nssm.exe" >nul

REM ----- Passo 4: config.ini apontando pro servidor -----
if not exist "%INSTALL_DIR%\config.ini" (
  (
    echo ; Fms247 Agent - configuracao gerada em %date% %time%
    echo ; Altere "url" se o servidor local trocar de endereco, e reinicie o servico.
    echo.
    echo [server]
    echo url = %SERVER_URL%
    echo.
    echo [agent]
    echo interval_metrics_sec = 60
    echo interval_events_sec = 300
    echo interval_update_sec = 3600
  ) > "%INSTALL_DIR%\config.ini"
)

REM ----- Passo 5: Venv + requirements -----
echo Criando ambiente virtual Python...
"%PYTHON_EXE%" -m venv "%INSTALL_DIR%\venv"
if not exist "%INSTALL_DIR%\venv\Scripts\python.exe" (
  echo ERRO: falha ao criar venv. Verifique instalacao do Python.
  pause
  exit /b 1
)
echo Instalando dependencias (psutil, requests)...
"%INSTALL_DIR%\venv\Scripts\python.exe" -m pip install --upgrade pip >nul
"%INSTALL_DIR%\venv\Scripts\python.exe" -m pip install -r "%INSTALL_DIR%\requirements.txt"
if %errorlevel% neq 0 (
  echo ERRO: falha ao instalar dependencias. Verifique conexao com internet.
  pause
  exit /b 1
)

REM ----- Passo 6: Registra servico via NSSM -----
echo Registrando servico Windows %SERVICE_NAME%...
"%INSTALL_DIR%\nssm.exe" install %SERVICE_NAME% "%INSTALL_DIR%\venv\Scripts\python.exe" "%INSTALL_DIR%\agent.py"
"%INSTALL_DIR%\nssm.exe" set %SERVICE_NAME% AppDirectory "%INSTALL_DIR%"
"%INSTALL_DIR%\nssm.exe" set %SERVICE_NAME% DisplayName "Fms247 Agent"
"%INSTALL_DIR%\nssm.exe" set %SERVICE_NAME% Description "Coleta CPU/RAM/disco e envia pro servidor local (Fms247)"
"%INSTALL_DIR%\nssm.exe" set %SERVICE_NAME% Start SERVICE_AUTO_START
"%INSTALL_DIR%\nssm.exe" set %SERVICE_NAME% AppStdout "%INSTALL_DIR%\logs\service.log"
"%INSTALL_DIR%\nssm.exe" set %SERVICE_NAME% AppStderr "%INSTALL_DIR%\logs\service.log"
"%INSTALL_DIR%\nssm.exe" set %SERVICE_NAME% AppThrottle 15000

echo Iniciando servico...
"%INSTALL_DIR%\nssm.exe" start %SERVICE_NAME%
timeout /t 3 /nobreak >nul
sc query %SERVICE_NAME% | find "RUNNING" >nul
if %errorlevel%==0 (
  echo.
  echo === Instalacao concluida com sucesso ===
  echo O agente esta rodando em segundo plano.
  echo Em cerca de 1 minuto a maquina devera aparecer na aba Agentes do FMS.
) else (
  echo.
  echo AVISO: O servico foi registrado mas nao parece estar rodando.
  echo Verifique logs em: %INSTALL_DIR%\logs\service.log
)
echo.
pause
"""

_UNINSTALL_BAT_TEMPLATE = r"""@echo off
REM ============================================================================
REM  Fms247 Agent - Desinstalador
REM  Rode como ADMINISTRADOR
REM ============================================================================
setlocal
set "INSTALL_DIR=C:\ProgramData\Fms247\Agent"
set "SERVICE_NAME=Fms247-Agent"

echo.
echo === Desinstalando Fms247 Agent ===
echo.

if exist "%INSTALL_DIR%\nssm.exe" (
  "%INSTALL_DIR%\nssm.exe" stop %SERVICE_NAME% >nul 2>&1
)
sc stop %SERVICE_NAME% >nul 2>&1
timeout /t 2 /nobreak >nul
taskkill /F /T /IM python.exe /FI "WINDOWTITLE eq %SERVICE_NAME%*" >nul 2>&1

if exist "%INSTALL_DIR%\nssm.exe" (
  "%INSTALL_DIR%\nssm.exe" remove %SERVICE_NAME% confirm >nul 2>&1
)

set /p DELDATA="Remover tambem a pasta de dados (token, logs, config)? [s/N]: "
if /i "%DELDATA%"=="s" (
  rmdir /S /Q "%INSTALL_DIR%"
  echo Pasta removida: %INSTALL_DIR%
) else (
  echo Pasta mantida: %INSTALL_DIR%
  echo Pra reinstalar depois, o token sera reaproveitado.
)

echo.
echo === Desinstalacao concluida ===
pause
"""


@app.get("/download/agente")
def download_agent(request: Request):
    """Gera e serve ZIP com agent.py + requirements + nssm + install.bat.
    Elimina a necessidade de buildar instalador no servidor local com PyInstaller/Inno.

    Cliente baixa, extrai em qualquer pasta, roda install.bat como admin:
      - Verifica Python 3.11+ instalado localmente
      - Cria venv em C:\\ProgramData\\Fms247\\Agent\\venv
      - Instala psutil + requests
      - Registra servico Windows via NSSM
      - Inicia o servico

    O SERVER_URL no config.ini e detectado a partir do host que acessou o
    endpoint - sem precisar hardcodar "http://servidor:9100".
    """
    import io
    import zipfile

    agent_py = _find_agent_source_py()
    agent_req = _find_agent_requirements()
    nssm_path = HERE / "assets" / "nssm.exe"

    missing = []
    if not agent_py:    missing.append("agent_src/agent.py")
    if not agent_req:   missing.append("agent_src/requirements.txt")
    if not nssm_path.exists(): missing.append("assets/nssm.exe")
    if missing:
        raise api_err(500, "api.err.server_incomplete", files=", ".join(missing))

    # Descobre URL do servidor a partir do Host header (http://host:porta)
    # Assim o config.ini sempre aponta pro endereco certo, mesmo que o servidor local
    # troque de nome/IP.
    host = request.headers.get("host", f"servidor:{PORT}")
    scheme = request.url.scheme if hasattr(request, "url") else "http"
    server_url = f"{scheme}://{host}"

    install_bat   = _INSTALL_BAT_TEMPLATE.replace("__SERVER_URL__", server_url)
    uninstall_bat = _UNINSTALL_BAT_TEMPLATE

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(agent_py,  arcname="agent.py")
        z.write(agent_req, arcname="requirements.txt")
        z.write(nssm_path, arcname="nssm.exe")
        z.writestr("install.bat",   install_bat)
        z.writestr("uninstall.bat", uninstall_bat)
        z.writestr("LEIAME.txt",
            "Fms247 Agent\r\n"
            "=================\r\n\r\n"
            f"Servidor: {server_url}\r\n\r\n"
            "Como instalar:\r\n"
            "  1) Extraia este ZIP em qualquer pasta\r\n"
            "  2) Clique com botao direito em install.bat e escolha 'Executar como administrador'\r\n"
            "  3) Aguarde a instalacao (~1 minuto) - o servico sera iniciado automaticamente\r\n"
            "  4) Verifique no servidor local (aba Agentes) que a maquina apareceu\r\n\r\n"
            "Como desinstalar:\r\n"
            "  Rode uninstall.bat como administrador\r\n\r\n"
            "Pre-requisito:\r\n"
            "  Python 3.11+ instalado nesta maquina (https://www.python.org/downloads/windows/).\r\n"
            "  Marque 'Add python.exe to PATH' ao instalar.\r\n"
        )

    buf.seek(0)
    version = _agent_version_from_source()
    filename = f"Fms247-Agent-v{version}.zip"
    return Response(
        content=buf.getvalue(),
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


# ---------------------------------------------------------------- MAIN

_startup_ts = time.time()


def main():
    try:
        # Dispara download do OUI IEEE em background (nao bloqueia o start)
        try:
            import mac_vendor as _mv
            _mv.init_ieee_cache(DATA_DIR)
        except Exception as e:
            log.warning("init_ieee_cache falhou: %s", e)

        # Sobe jobs de fundo
        threading.Thread(target=scheduler_loop, daemon=True).start()
        threading.Thread(target=ping_loop, daemon=True).start()
        if os.name == "nt":
            threading.Thread(target=wmi_loop, daemon=True).start()
        else:
            log.info("Nao-Windows: wmi_loop desabilitado (dev)")

        # Autodiscovery UDP (porta 9101): agents na mesma subnet nos encontram
        # sozinhos via broadcast, sem precisar hardcode de IP no config.ini.
        # Se a porta esta ocupada ou firewall bloqueia, degrada pra agents
        # tendo que apontar manualmente - nao e fatal.
        try:
            import discovery as _discovery
            _discovery.start_discovery_server(server_port=PORT)
        except Exception as e:
            log.warning("discovery nao subiu (nao fatal): %s", e)

        log.info("Servindo em http://%s:%d/", HOST, PORT)
        uvicorn.run(app, host=HOST, port=PORT, log_level="warning", access_log=False)
    except Exception as e:
        # Loga o erro no arquivo ANTES de morrer, pra diagnostico conseguir pegar
        log.exception("FATAL no main(): %s", e)
        # Imprime tambem no stderr pro NSSM capturar em service-stderr.log
        import traceback
        traceback.print_exc()
        raise


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        # Ultima linha de defesa - garantia de que o erro vai pra algum lugar
        import sys, traceback
        sys.stderr.write(f"FATAL: {type(e).__name__}: {e}\n")
        traceback.print_exc(file=sys.stderr)
        sys.exit(1)

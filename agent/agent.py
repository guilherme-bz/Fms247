"""
Fms247 Agent - roda nas maquinas Windows como servico Fms247-Agent.

Primeira execucao:  POST /api/agents/enroll -> guarda token.dat
Checkins:           POST /api/agents/{token}/metrics a cada 60s
Eventos:            POST /api/agents/{token}/events a cada 300s
Autoupdate:         compara versao, baixa novo exe, se substitui

A URL do servidor vem embutida pelo instalador Inno Setup atraves do arquivo
config.ini copiado para C:\\ProgramData\\Fms247\\Agent\\
"""

from __future__ import annotations

import configparser
import ctypes
import json
import logging
import os
import platform
import socket
import sys
import time
import uuid
from datetime import datetime
from pathlib import Path

try:
    import psutil
    import requests
except ImportError as e:
    print(f"Dependencia faltando: {e}")
    print("Rode: pip install -r requirements.txt")
    sys.exit(1)


# ---------------------------------------------------------------- CONSTANTES

VERSION = "1.9.1"

if os.name == "nt":
    DATA_DIR = Path(r"C:\ProgramData\Fms247\Agent")
else:
    DATA_DIR = Path.home() / ".formatofms-agent"  # dev
DATA_DIR.mkdir(parents=True, exist_ok=True)

CONFIG_INI = DATA_DIR / "config.ini"
TOKEN_FILE = DATA_DIR / "token.dat"
LOG_DIR    = DATA_DIR / "logs"
LOG_DIR.mkdir(exist_ok=True)

LOG_FILE = str(LOG_DIR / f"agent-{datetime.now().strftime('%Y-%m-%d')}.log")


# ---------------------------------------------------------------- LOGGING

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
log = logging.getLogger("fms.agent")
log.info("=" * 50)
log.info("Fms247 Agent v%s iniciando", VERSION)
log.info("Pasta de dados: %s", DATA_DIR)


# ---------------------------------------------------------------- CONFIG

def load_config() -> dict:
    """Le config.ini (gerado pelo instalador com a URL do servidor)."""
    cfg = configparser.ConfigParser()
    if CONFIG_INI.exists():
        cfg.read(CONFIG_INI, encoding="utf-8")
    return {
        "server_url":       cfg.get("server", "url", fallback="http://servidor:9100"),
        "interval_metrics": cfg.getint("agent", "interval_metrics_sec", fallback=60),
        "interval_events":  cfg.getint("agent", "interval_events_sec", fallback=300),
        "interval_update":  cfg.getint("agent", "interval_update_sec", fallback=3600),
    }


def save_server_url(new_url: str) -> None:
    """Persiste a URL do servidor no config.ini. Usado quando a autodiscovery
    encontra o server numa rede diferente, pra proximos reboots nao precisar
    redescobrir."""
    cfg = configparser.ConfigParser()
    if CONFIG_INI.exists():
        try:
            cfg.read(CONFIG_INI, encoding="utf-8")
        except Exception:
            pass
    if "server" not in cfg:
        cfg["server"] = {}
    cfg["server"]["url"] = new_url
    try:
        CONFIG_INI.parent.mkdir(parents=True, exist_ok=True)
        with open(CONFIG_INI, "w", encoding="utf-8") as f:
            cfg.write(f)
        log.info("config.ini atualizado: server.url = %s", new_url)
    except OSError as e:
        log.warning("nao consegui gravar config.ini: %s", e)


# ------------------------------------------------- AUTODISCOVERY (v1.1.2+)
#
# Quando a URL do config.ini nao responde (hostname nao resolve, conexao
# recusada, timeout), o agent manda broadcast UDP em 255.255.255.255:9101
# com payload b"FMS247?". O servidor (modulo discovery.py) responde com
# b"FMS247|http://<ip>:9100" direcionado. Agent usa essa URL e salva no
# config.ini pra proxima inicializacao nao precisar redescobrir.
#
# Isso elimina a necessidade de editar config.ini manualmente - deploy em
# massa via GPO/MSI funciona sem configuracao por maquina.

DISCOVERY_PORT = 9101
DISCOVERY_MAGIC_REQUEST = b"FMS247?"
DISCOVERY_MAGIC_PREFIX  = b"FMS247|"


def discover_server(timeout: float = 2.0) -> str | None:
    """Manda broadcast UDP e aguarda ate `timeout` segundos por resposta.
    Retorna a URL do servidor (ex 'http://192.168.1.10:9100') ou None.

    Usa broadcast 255.255.255.255 que funciona na subnet local. Routers
    nao propagam por default, entao fora da LAN precisa de URL manual.
    """
    import socket as _sock
    log.info("Autodiscovery: enviando broadcast UDP em 255.255.255.255:%d...",
             DISCOVERY_PORT)
    try:
        s = _sock.socket(_sock.AF_INET, _sock.SOCK_DGRAM)
        s.setsockopt(_sock.SOL_SOCKET, _sock.SO_BROADCAST, 1)
        s.settimeout(timeout)
        s.bind(("", 0))  # porta ephemeral pra receber a resposta
        s.sendto(DISCOVERY_MAGIC_REQUEST, ("255.255.255.255", DISCOVERY_PORT))
        # Pode vir multiplas respostas (varios servers na LAN), pega a primeira
        data, addr = s.recvfrom(256)
        s.close()
        if data.startswith(DISCOVERY_MAGIC_PREFIX):
            url = data[len(DISCOVERY_MAGIC_PREFIX):].decode("ascii", errors="replace")
            log.info("Autodiscovery: servidor respondeu em %s -> %s", addr[0], url)
            return url
        log.warning("Autodiscovery: resposta de %s ignorada (payload inesperado)", addr)
        return None
    except _sock.timeout:
        log.info("Autodiscovery: ninguem respondeu em %.1fs (sem server na LAN?)",
                 timeout)
        return None
    except OSError as e:
        log.warning("Autodiscovery: erro de socket: %s", e)
        return None


def ensure_server_reachable() -> bool:
    """Confere que CFG['server_url'] responde no /api/health. Se falhar com
    erro de rede (DNS, conn refused, timeout), dispara autodiscovery e
    atualiza CFG+config.ini com a URL descoberta.

    Retorna True se CFG['server_url'] esta reachable ao fim.
    """
    url = CFG["server_url"].rstrip("/") + "/api/health"
    try:
        r = HTTP.get(url, timeout=5)
        if r.status_code < 500:
            log.debug("Servidor atual responde (%s)", url)
            return True
    except requests.exceptions.ConnectionError as e:
        log.warning("Servidor %s nao respondeu: %s", CFG["server_url"], e)
    except requests.exceptions.Timeout:
        log.warning("Servidor %s deu timeout", CFG["server_url"])
    except Exception as e:
        log.warning("Erro inesperado consultando %s: %s", CFG["server_url"], e)

    # Falhou - tenta autodiscovery
    discovered = discover_server(timeout=2.0)
    if discovered:
        CFG["server_url"] = discovered
        save_server_url(discovered)
        return True
    log.warning("Autodiscovery falhou. Agent vai continuar tentando a URL antiga: %s",
                CFG["server_url"])
    return False


CFG = load_config()
log.info("Servidor: %s", CFG["server_url"])

# Sessao HTTP com User-Agent identificando versao do agente. O servidor usa
# isso pra atualizar agents.version quando a maquina for reinstalada e o
# token.dat for preservado (fluxo comum de upgrade).
HTTP = requests.Session()
HTTP.headers.update({"User-Agent": f"Fms247-Agent/{VERSION}"})


# ---------------------------------------------------------------- TOKEN

def load_token() -> str | None:
    if TOKEN_FILE.exists():
        return TOKEN_FILE.read_text().strip() or None
    return None


def save_token(token: str) -> None:
    TOKEN_FILE.write_text(token, encoding="utf-8")
    # Trava a ACL pra SYSTEM na producao (Windows)
    if os.name == "nt":
        try:
            os.system(f'icacls "{TOKEN_FILE}" /inheritance:r /grant:r "SYSTEM:(F)" "Administrators:(F)" >nul 2>&1')
        except Exception:
            pass


# ---------------------------------------------------------------- ENROLL

def hostname() -> str:
    return socket.gethostname().upper()


def get_mac() -> str:
    try:
        mac = uuid.getnode()
        return ":".join(f"{(mac >> i) & 0xff:02x}" for i in range(40, -1, -8))
    except Exception:
        return ""


def get_domain() -> str:
    if os.name != "nt":
        return ""
    try:
        import subprocess
        r = subprocess.run(
            ["wmic", "computersystem", "get", "domain", "/value"],
            capture_output=True, text=True, timeout=10,
        )
        for line in r.stdout.splitlines():
            if line.strip().lower().startswith("domain="):
                return line.split("=", 1)[1].strip()
    except Exception:
        pass
    return ""


def get_os() -> str:
    return platform.platform()


def collect_hwinfo() -> dict:
    """Snapshot de hardware (enviado no enroll e 1x por dia).

    Usa psutil pra memoria/CPU e WMI (via wmic CLI) pra fabricante/modelo
    no Windows. Em outros SOs cai no platform.processor() + cpu_count().
    """
    info = {}
    try:
        info["mem_total_bytes"] = int(psutil.virtual_memory().total)
    except Exception:
        pass
    try:
        info["cpu_threads"] = int(psutil.cpu_count(logical=True) or 0) or None
        info["cpu_cores"]   = int(psutil.cpu_count(logical=False) or 0) or None
    except Exception:
        pass
    # CPU model + manufacturer/model no Windows.
    #
    # Hierarquia de fontes (v1.7.1+):
    #   1) Registro do Windows (HKLM\HARDWARE\...) - MAIS confiavel, nunca
    #      falha em CPU Intel ou AMD, nao depende de WMI/wmic. Historicamente
    #      algumas CPUs AMD retornavam vazio em Win32_Processor.Name.
    #   2) wmic (deprecated no Win11 22H2, removido em 24H2+)
    #   3) PowerShell + Get-CimInstance (fallback moderno)
    if os.name == "nt":
        import subprocess

        def _registry_cpu_name() -> str:
            """Le o nome da CPU do registro do Windows. Funciona em qualquer
            CPU Intel/AMD/ARM, nao depende de WMI, imediato. Fonte canonica
            colocada pelo kernel no boot."""
            try:
                import winreg
                with winreg.OpenKey(
                    winreg.HKEY_LOCAL_MACHINE,
                    r"HARDWARE\DESCRIPTION\System\CentralProcessor\0",
                ) as key:
                    name, _ = winreg.QueryValueEx(key, "ProcessorNameString")
                    return " ".join(str(name).split()) if name else ""
            except Exception as e:
                log.debug("registro CPU falhou: %s", e)
                return ""

        def _registry_system(value_name: str) -> str:
            """Le campo do SMBIOS (manufacturer, model) do registro."""
            try:
                import winreg
                with winreg.OpenKey(
                    winreg.HKEY_LOCAL_MACHINE,
                    r"HARDWARE\DESCRIPTION\System\BIOS",
                ) as key:
                    v, _ = winreg.QueryValueEx(key, value_name)
                    return " ".join(str(v).split()) if v else ""
            except Exception:
                return ""

        def _wmic(section: str, field: str) -> str:
            try:
                r = subprocess.run(
                    ["wmic", section, "get", field, "/value"],
                    capture_output=True, text=True, timeout=15,
                )
                for line in r.stdout.splitlines():
                    s = line.strip()
                    if "=" in s:
                        v = s.split("=", 1)[1].strip()
                        if v:
                            return v
            except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
                pass
            return ""

        def _ps_cim(classe: str, prop: str) -> str:
            """Fallback via PowerShell + CIM pros Windows que removeram wmic."""
            try:
                cmd = [
                    "powershell.exe", "-NoProfile", "-NonInteractive",
                    "-Command",
                    f"(Get-CimInstance -ClassName {classe} | "
                    f"Select-Object -ExpandProperty {prop}) -join ' + '"
                ]
                r = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
                v = (r.stdout or "").strip()
                return " ".join(v.split()) if v else ""
            except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
                return ""

        try:
            # 1) Registro primeiro - imediato e definitivo
            cpu_model = _registry_cpu_name()
            # 2) wmic fallback
            if not cpu_model:
                cpu_model = _wmic("cpu", "Name")
            # 3) PowerShell CIM fallback
            if not cpu_model:
                cpu_model = _ps_cim("Win32_Processor", "Name")
            if cpu_model:
                info["cpu_model"] = cpu_model
                log.debug("CPU name via registro/wmic/ps: %s", cpu_model)

            # Manufacturer / Model do sistema (SMBIOS)
            manufacturer = (_registry_system("SystemManufacturer")
                            or _wmic("computersystem", "Manufacturer")
                            or _ps_cim("Win32_ComputerSystem", "Manufacturer"))
            model = (_registry_system("SystemProductName")
                     or _wmic("computersystem", "Model")
                     or _ps_cim("Win32_ComputerSystem", "Model"))
            if manufacturer:
                info["manufacturer"] = manufacturer
            if model:
                info["model"] = model
        except Exception as e:
            log.debug("coleta hwinfo: %s", e)
    else:
        try:
            info["cpu_model"] = platform.processor() or "unknown"
        except Exception:
            pass
    return info


# Filtro de contas "de sistema" no Windows - nao aparecem como usuarios reais
_SYSTEM_USERS = {
    "system", "local service", "network service",
    "umfd-0", "umfd-1", "umfd-2", "umfd-3",
    "dwm-1", "dwm-2", "dwm-3", "dwm-4",
    "font driver host", "window manager",
}


def collect_sessions() -> list[dict]:
    """Lista de usuarios logados neste host (sessoes interativas).

    Usa psutil.users(). Filtra contas de servico do Windows (SYSTEM, DWM-*,
    UMFD-*). Retorna lista possivelmente vazia.
    """
    out = []
    try:
        for u in psutil.users():
            name = (u.name or "").strip()
            if not name:
                continue
            # Filtra DWM-1\user (prefixo de servico). Ex: "DWM-1" ou "Window Manager\DWM-1"
            check = name.lower().split("\\")[-1]
            if check in _SYSTEM_USERS:
                continue
            if check.startswith(("dwm-", "umfd-")):
                continue
            out.append({
                "name":      name,
                "terminal":  (u.terminal or "") or None,
                "logged_at": float(u.started) if u.started else None,
            })
    except Exception as e:
        log.debug("coleta sessions: %s", e)
    return out


def collect_top_procs(n: int = 10) -> list[dict]:
    """Coleta os N processos com maior uso de CPU no momento.

    O primeiro psutil.cpu_percent() devolve 0 na primeira chamada por processo,
    entao faz uma leitura warmup, espera 0.5s e le de novo.
    """
    try:
        procs = list(psutil.process_iter(["pid", "name"]))
        # warmup
        for p in procs:
            try:
                p.cpu_percent(interval=None)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        time.sleep(0.5)
        out = []
        ncpu = psutil.cpu_count(logical=True) or 1
        for p in procs:
            try:
                cpu = p.cpu_percent(interval=None) / ncpu  # normaliza por core
                mem = p.memory_info().rss // (1024 * 1024)  # MB
                out.append({
                    "name": p.info.get("name") or "?",
                    "cpu":  round(cpu, 1),
                    "ram_mb": int(mem),
                    "pid": p.info.get("pid"),
                })
            except (psutil.NoSuchProcess, psutil.AccessDenied, Exception):
                pass
        out.sort(key=lambda x: x["cpu"], reverse=True)
        return out[:n]
    except Exception as e:
        log.debug("coleta top_procs: %s", e)
        return []


def enroll() -> str:
    """Faz enroll no servidor e devolve o token."""
    payload = {
        "hostname": hostname(),
        "mac":      get_mac(),
        "domain":   get_domain(),
        "os":       get_os(),
        "version":  VERSION,
    }
    url = CFG["server_url"].rstrip("/") + "/api/agents/enroll"
    log.info("Enroll -> %s", url)
    r = HTTP.post(url, json=payload, timeout=30)
    r.raise_for_status()
    token = r.json()["token"]
    save_token(token)
    log.info("Enrolado. Token salvo.")
    return token


# ---------------------------------------------------------------- COLETA

# Marker file pra detectar Fast Startup do Windows. O boot_time do kernel nao
# reseta no shutdown normal quando Fast Startup esta ligado - aparenta uptime
# de dias apos ligar/desligar. Gravamos o ts da ultima metrica; se o kernel
# afirma boot ANTES do nosso ultimo checkin, o kernel esta mentindo.
_LAST_CHECKIN_FILE = DATA_DIR / "last_checkin.ts"


def _read_last_checkin_ts() -> float | None:
    try:
        if _LAST_CHECKIN_FILE.exists():
            return float(_LAST_CHECKIN_FILE.read_text(encoding="utf-8").strip())
    except (ValueError, OSError):
        pass
    return None


def _save_last_checkin_ts(ts: float) -> None:
    try:
        _LAST_CHECKIN_FILE.write_text(str(ts), encoding="utf-8")
    except OSError as e:
        log.debug("Nao consegui gravar last_checkin: %s", e)


def _effective_uptime_sec() -> int:
    """Calcula uptime real, detectando Fast Startup do Windows.

    Comportamento:
      - Boot normal (sem Fast Startup) ou sem historico: usa psutil.boot_time()
      - Boot com Fast Startup + historico: se o kernel afirma boot ANTES do
        ultimo checkin, retorna (now - last_checkin), que e um uptime
        conservador mas CORRETO (a maquina ficou offline ate last_checkin + X).

    Precisao limite: 1x o intervalo de checkin do agent (default 60s).
    """
    kernel_uptime = int(time.time() - psutil.boot_time())
    last_checkin = _read_last_checkin_ts()
    if last_checkin is None:
        return kernel_uptime
    now = time.time()
    kernel_boot_epoch = now - kernel_uptime
    # Se o kernel diz que bootou ANTES do agent fazer o ultimo checkin,
    # e Fast Startup. Usa tempo desde last_checkin como uptime.
    # Margem de 60s evita pequenos clock skews.
    if kernel_boot_epoch < (last_checkin - 60):
        secs_since_last = int(now - last_checkin)
        log.debug("Fast Startup detectado: kernel_uptime=%ds mas "
                  "last_checkin=%ds atras. Usando %ds.",
                  kernel_uptime, int(now - last_checkin), secs_since_last)
        return secs_since_last
    return kernel_uptime


def collect_metrics() -> dict:
    """Coleta snapshot rapido de CPU/RAM/disco/uptime/processos."""
    m = {}
    try:
        m["cpu_pct"] = float(psutil.cpu_percent(interval=0.5))
        vm = psutil.virtual_memory()
        m["mem_used_bytes"]  = int(vm.used)
        m["mem_total_bytes"] = int(vm.total)
        m["mem_pct"]         = float(vm.percent)
        # Uptime com detecao de Fast Startup (v1.9.1+). Fallback silencioso
        # pra psutil.boot_time() se o marker ainda nao existir.
        m["uptime_sec"]      = _effective_uptime_sec()
        # Grava o ts deste checkin pra proxima comparacao sobreviver reboot.
        _save_last_checkin_ts(time.time())
    except Exception as e:
        log.debug("coleta basica: %s", e)

    try:
        for d in psutil.disk_partitions(all=False):
            if "cdrom" in d.opts or d.fstype == "":
                continue
            try:
                u = psutil.disk_usage(d.mountpoint)
                name = d.device.replace("\\", "").replace(":", "").lower() or "root"
                m[f"disk_{name}_pct"]         = float(u.percent)
                m[f"disk_{name}_free_bytes"]  = int(u.free)
                m[f"disk_{name}_total_bytes"] = int(u.total)
            except Exception:
                pass
    except Exception as e:
        log.debug("coleta discos: %s", e)

    return m


def collect_events() -> list[dict]:
    """Eventos novos (basico v0.1.0: so varredura de servicos down)."""
    events = []
    if os.name == "nt":
        try:
            for svc in psutil.win_service_iter():
                try:
                    info = svc.as_dict()
                    if info.get("status") == "stopped" and info.get("start_type") == "automatic":
                        events.append({
                            "ts":       datetime.utcnow().isoformat(),
                            "severity": "warn",
                            "source":   "service",
                            "message":  f"Servico automatico parado: {info['name']}",
                        })
                except Exception:
                    pass
        except Exception as e:
            log.debug("eventos servicos: %s", e)
    return events[:20]  # cap 20 por checkin


# ---------------------------------------------------------------- SYSTEM EVENTS
# Event Log do Windows (System/Application) - crucial pra diagnostico de crash.
# IDs mais importantes:
#   41   Kernel-Power     crit - sistema travou (nao desligou corretamente)
#   1001 BugCheck         crit - BSOD com codigo do erro
#   6008 EventLog         crit - shutdown anterior foi inesperado
#   6005 EventLog         info - log started (boot)
#   6006 EventLog         info - log stopped (shutdown limpo)
#   7000-7045 SvcCtrl    warn - servico nao conseguiu iniciar / parou
#   7 Disk               crit - falha de setor de disco
#   51 Disk              crit - erro de paging
#   129 storahci         warn - timeout em disco
_SYSTEM_EVENT_IDS = [41, 1001, 6008, 6005, 6006, 7000, 7001, 7023, 7024, 7026,
                     7031, 7034, 7, 51, 129]

_LAST_EVENT_FILE = Path(r"C:\ProgramData\Fms247\Agent\last_event.ts") \
                   if os.name == "nt" else Path.home() / ".formato-fms-agent-last-event"


def _severity_for_event_id(event_id: int, level: int | None = None) -> str:
    """Mapeia Event ID -> severidade pra UI colorir corretamente."""
    if event_id in (41, 1001, 6008, 7, 51):
        return "crit"
    if event_id in (7000, 7001, 7023, 7024, 7026, 7031, 7034, 129):
        return "warn"
    if event_id in (6005, 6006):
        return "info"
    # Fallback pelo level do EventLog: 1=crit, 2=err, 3=warn, 4=info
    if level in (1, 2):
        return "crit"
    if level == 3:
        return "warn"
    return "info"


def _load_last_event_ts() -> str | None:
    """Ultimo ts de system event enviado - evita duplicar na proxima coleta."""
    try:
        if _LAST_EVENT_FILE.exists():
            s = _LAST_EVENT_FILE.read_text(encoding="utf-8").strip()
            if s:
                return s
    except Exception:
        pass
    return None


def _save_last_event_ts(ts: str) -> None:
    try:
        _LAST_EVENT_FILE.parent.mkdir(parents=True, exist_ok=True)
        _LAST_EVENT_FILE.write_text(ts, encoding="utf-8")
    except Exception as e:
        log.debug("nao conseguiu salvar last_event.ts: %s", e)


def collect_system_events() -> list[dict]:
    """Le Event Log do Windows (System + Application) via PowerShell,
    filtra por IDs de interesse, devolve so os NOVOS (posteriores ao
    ultimo ts enviado).

    Primeira execucao no agente (sem arquivo last_event.ts): pega os
    ultimos 10 min pra nao inundar.
    """
    if os.name != "nt":
        return []
    import subprocess, json as _json
    last_ts = _load_last_event_ts()
    if last_ts:
        # Pega eventos novos depois do ultimo que mandamos
        start_clause = f"StartTime=[datetime]::Parse('{last_ts}')"
    else:
        # Primeira coleta: so os ultimos 10 min pra limitar
        start_clause = "StartTime=(Get-Date).AddMinutes(-10)"

    ids_str = ",".join(str(i) for i in _SYSTEM_EVENT_IDS)
    # Rodamos uma chamada por log (System + Application) pra pegar os
    # dois sem complicar o FilterHashtable
    all_events = []
    for log_name in ("System", "Application"):
        try:
            ps_cmd = (
                f"$ErrorActionPreference='SilentlyContinue'; "
                f"Get-WinEvent -FilterHashtable @{{"
                f"LogName='{log_name}';"
                f"{start_clause};"
                f"Id={ids_str}"
                f"}} -MaxEvents 100 -ErrorAction SilentlyContinue | "
                f"Select-Object @{{N='ts';E={{$_.TimeCreated.ToUniversalTime().ToString('o')}}}},"
                f"Id,LevelDisplayName,Level,ProviderName,"
                f"@{{N='Message';E={{$_.Message -replace '\\s+',' ' -replace '^(.{{,500}}).*','$1'}}}} | "
                f"ConvertTo-Json -Compress"
            )
            r = subprocess.run(
                ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", ps_cmd],
                capture_output=True, text=True, timeout=30,
            )
            out = (r.stdout or "").strip()
            if not out:
                continue
            data = _json.loads(out)
            # ConvertTo-Json retorna dict quando so 1 evento, lista quando varios
            if isinstance(data, dict):
                data = [data]
            for ev in data:
                event_id = int(ev.get("Id") or 0)
                ts = ev.get("ts") or datetime.utcnow().isoformat()
                sev = _severity_for_event_id(event_id, ev.get("Level"))
                provider = ev.get("ProviderName") or "?"
                msg = ev.get("Message") or ""
                full_msg = f"[EventID {event_id} / {provider}] {msg}"
                all_events.append({
                    "ts":       ts,
                    "severity": sev,
                    "source":   f"winlog_{log_name.lower()}_{event_id}",
                    "message":  full_msg[:800],
                })
        except (FileNotFoundError, subprocess.TimeoutExpired, OSError) as e:
            log.debug("Get-WinEvent %s: %s", log_name, e)
        except Exception as e:
            log.debug("parse Get-WinEvent %s: %s", log_name, e)

    # Ordena por ts e salva o mais recente pra proxima coleta
    if all_events:
        all_events.sort(key=lambda e: e["ts"])
        _save_last_event_ts(all_events[-1]["ts"])
        log.info("collect_system_events: %d evento(s) novo(s) do EventLog",
                 len(all_events))
    return all_events[:200]  # cap 200 por ciclo


# ---------------------------------------------------------------- ENVIOS

def send_metrics(token: str) -> bool:
    try:
        metrics = collect_metrics()
        url = CFG["server_url"].rstrip("/") + f"/api/agents/{token}/metrics"
        r = HTTP.post(url, json={"metrics": metrics}, timeout=30)
        if r.status_code == 403:
            log.warning("Token revogado - fazendo novo enroll")
            TOKEN_FILE.unlink(missing_ok=True)
            return False
        r.raise_for_status()
        return True
    except Exception as e:
        log.warning("send_metrics falhou: %s", e)
        return True  # mantem o token


def send_events(token: str) -> bool:
    try:
        events = collect_events()
        # Junta eventos do Windows Event Log (BSODs, crashes, services) - crucial
        # pra diagnostico de travamento. So no Windows.
        if os.name == "nt":
            try:
                win_events = collect_system_events()
                events.extend(win_events)
            except Exception as e:
                log.warning("collect_system_events: %s", e)
        if not events:
            return True
        # Envia em lotes de 50 pra nao bater em limites do servidor
        url = CFG["server_url"].rstrip("/") + f"/api/agents/{token}/events"
        for i in range(0, len(events), 50):
            batch = events[i:i+50]
            r = HTTP.post(url, json={"events": batch}, timeout=30)
            r.raise_for_status()
        return True
    except Exception as e:
        log.warning("send_events falhou: %s", e)
        return True


def send_hwinfo(token: str) -> bool:
    """Envia snapshot de hardware (idempotente, pode ser chamado varias vezes)."""
    try:
        hw = collect_hwinfo()
        if not hw:
            return True
        url = CFG["server_url"].rstrip("/") + f"/api/agents/{token}/hwinfo"
        r = HTTP.post(url, json=hw, timeout=30)
        if r.status_code == 403:
            return False
        r.raise_for_status()
        log.info("hwinfo enviado (%d campos)", len(hw))
        return True
    except Exception as e:
        log.warning("send_hwinfo falhou: %s", e)
        return True


def send_sessions(token: str) -> bool:
    """Envia a lista atual de usuarios logados. Pode ser lista vazia (= ninguem
    logado), e isso e informativo, entao sempre envia."""
    try:
        users = collect_sessions()
        url = CFG["server_url"].rstrip("/") + f"/api/agents/{token}/session"
        r = HTTP.post(url, json={"users": users}, timeout=30)
        if r.status_code == 403:
            return False
        r.raise_for_status()
        return True
    except Exception as e:
        log.warning("send_sessions falhou: %s", e)
        return True


def send_procs(token: str) -> bool:
    """Envia top 10 processos por uso de CPU."""
    try:
        procs = collect_top_procs(10)
        if not procs:
            return True
        url = CFG["server_url"].rstrip("/") + f"/api/agents/{token}/procs"
        r = HTTP.post(url, json={"procs": procs}, timeout=30)
        if r.status_code == 403:
            return False
        r.raise_for_status()
        return True
    except Exception as e:
        log.warning("send_procs falhou: %s", e)
        return True


def check_update(token: str) -> None:
    """Consulta versao no servidor, baixa se tiver mais nova. (stub v0.1.0: so loga)."""
    try:
        url = CFG["server_url"].rstrip("/") + f"/api/agents/{token}/version"
        r = HTTP.get(url, timeout=15)
        if r.status_code != 200:
            return
        latest = r.json().get("latest", VERSION)
        if latest != VERSION:
            log.info("Nova versao disponivel: %s (atual: %s). Autoupdate em breve.", latest, VERSION)
            # v0.1.0: autoupdate nao implementado - tecnico roda o novo .exe manualmente
    except Exception as e:
        log.debug("check_update: %s", e)


# ---------------------------------------------------------------- MAIN LOOP

def main_loop():
    token = load_token()
    freshly_enrolled = False
    last_hwinfo_ts = 0.0
    last_procs_ts  = 0.0
    last_discovery_ts = 0.0
    HWINFO_INTERVAL_SEC = 24 * 3600   # 1x por dia
    PROCS_INTERVAL_SEC  = 300          # 5 min
    DISCOVERY_RETRY_SEC = 60           # re-tenta discovery no maximo a cada 1min
                                        # (evita broadcast storm se LAN nao tem server)

    # Primeira tentativa de alcancar o servidor. Se falhar, roda autodiscovery.
    ensure_server_reachable()

    while True:
        try:
            if not token:
                # Antes de tentar enroll, confirma que o server esta reachable.
                # Se nao, redescobre. Rate-limited pra nao broadcast toda vez.
                if (time.time() - last_discovery_ts) > DISCOVERY_RETRY_SEC:
                    ensure_server_reachable()
                    last_discovery_ts = time.time()
                token = enroll()
                freshly_enrolled = True
            # hwinfo: envia logo apos enroll e 1x por dia
            if freshly_enrolled or (time.time() - last_hwinfo_ts) > HWINFO_INTERVAL_SEC:
                if send_hwinfo(token):
                    last_hwinfo_ts = time.time()
                freshly_enrolled = False
            # ciclo de metricas
            if not send_metrics(token):
                token = None  # forca re-enroll no proximo ciclo
                time.sleep(10)
                continue
            # sessoes ativas (quem esta logado) - envia a cada ciclo de metricas
            send_sessions(token)
            # processos a cada ~5min
            if (time.time() - last_procs_ts) > PROCS_INTERVAL_SEC:
                if send_procs(token):
                    last_procs_ts = time.time()
            # eventos a cada N ciclos
            if int(time.time()) % CFG["interval_events"] < CFG["interval_metrics"]:
                send_events(token)
            # update check a cada hora
            if int(time.time()) % CFG["interval_update"] < CFG["interval_metrics"]:
                check_update(token)
            time.sleep(CFG["interval_metrics"])
        except KeyboardInterrupt:
            log.info("Interrompido pelo usuario")
            break
        except requests.exceptions.ConnectionError as e:
            # Erro de rede (DNS nao resolve, conn refused, timeout) - o servidor
            # pode ter mudado de IP. Dispara autodiscovery com rate-limit.
            log.warning("Falha de rede: %s", e)
            if (time.time() - last_discovery_ts) > DISCOVERY_RETRY_SEC:
                if ensure_server_reachable():
                    log.info("Server redescoberto - retomando")
                last_discovery_ts = time.time()
            time.sleep(CFG["interval_metrics"])
        except Exception as e:
            log.exception("Erro no loop: %s", e)
            time.sleep(60)


if __name__ == "__main__":
    main_loop()

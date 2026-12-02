"""
Fms247 - Lookup de fabricante por MAC address (OUI).

Duas fontes de OUI:
  1) IEEE oficial: ~50k OUIs, baixado uma vez e cacheado em
     C:\\ProgramData\\Fms247\\oui_cache.csv (atualiza a cada 7 dias).
  2) Base hardcoded (~80 vendors curados) como fallback quando a IEEE nao
     esta acessivel (sem internet na primeira execucao).

A base hardcoded tambem complementa com dicas de categoria (ex: Hikvision
-> camera, Raspberry Pi -> raspberry_pi), que o CSV do IEEE nao traz. Pra
OUIs resolvidos pelo IEEE, retornamos vendor sem categoria sugerida - a
classificacao continua vindo do hostname/porta.

Fms247 do MAC aceito pela lookup: qualquer com 12 digitos hex, separadores
opcionais (AA:BB:CC:DD:EE:FF, AA-BB-CC-DD-EE-FF, AABBCCDDEEFF).

Lookup do ARP:
- get_mac_for_ip(ip) usa 'arp -a <ip>' (Windows) ou '/proc/net/arp' (Linux).
- Limitado a MAC na MESMA SUBNET do servidor que roda - ARP nao atravessa
  roteador. Hosts em outras VLANs vem sem MAC (ou com MAC do gateway).
- Nao chama o kernel pra uma consulta extra: antes de olhar a ARP, deve ter
  rolado um ping no IP recentemente (o scanner.probe_host faz isso).
"""

from __future__ import annotations

import csv
import io
import logging
import os
import platform
import re
import ssl
import subprocess
import threading
import time
import urllib.request
from pathlib import Path

log = logging.getLogger("fms.mac_vendor")

_WINDOWS = platform.system() == "Windows"

# ---------------------------------------------------------------- OUI BASE
#
# Chave: primeiros 3 bytes do MAC em UPPERCASE sem separador (6 chars hex).
# Valor: (nome_do_fabricante, categoria_sugerida ou None)
#
# A categoria sugerida bate com as keys de scanner.CLASSIFICATION_HINTS.
# None significa que o fabricante faz varias coisas - nao decide classe.
#
# Fonte: standards-oui.ieee.org/oui/oui.txt (curado manualmente pros vendors
# comuns no Brasil + lista clasica de infra).
OUI_DB: dict[str, tuple[str, str | None]] = {
    # ========== Impressoras ==========
    "001B78": ("HP", "printer"),
    "001E0B": ("HP", "printer"),
    "002481": ("HP", "printer"),
    "00306E": ("HP", "printer"),
    "D4C944": ("HP", "printer"),
    "E4E749": ("HP", "printer"),
    "1062E5": ("HP", "printer"),
    "001019": ("Lexmark", "printer"),
    "0020000": ("Lexmark", "printer"),
    "00044F": ("Lexmark", "printer"),
    "002500": ("Lexmark", "printer"),
    "0000AA": ("Xerox", "printer"),
    "001B4D": ("Brother", "printer"),
    "0080A1": ("Brother", "printer"),
    "001D3C": ("Brother", "printer"),
    "30055C": ("Brother", "printer"),
    "001BA9": ("Brother", "printer"),
    "001727": ("Kyocera", "printer"),
    "00C0EE": ("Kyocera", "printer"),
    "001ED6": ("Kyocera", "printer"),
    "A41139": ("Kyocera", "printer"),
    "002655": ("Epson", "printer"),
    "AC183E": ("Epson", "printer"),
    "A4EE57": ("Epson", "printer"),
    "D86DF7": ("Canon", "printer"),
    "001E8F": ("Canon", "printer"),
    "001BB3": ("Canon", "printer"),
    "0000B4": ("Ricoh", "printer"),
    "000674": ("Ricoh", "printer"),
    "001984": ("Ricoh", "printer"),
    "00A046": ("Zebra", "printer"),
    "000D84": ("Zebra", "printer"),
    "AC3FA4": ("Zebra", "printer"),

    # ========== Rede (Switch/Router/AP) ==========
    "000142": ("Cisco", None),       # Cisco faz switch/router/AP/telefone
    "00000C": ("Cisco", None),
    "000163": ("Cisco", None),
    "00175A": ("Cisco", None),
    "001A2F": ("Cisco", None),
    "ECBD1D": ("Cisco", None),
    "F09FC2": ("Ubiquiti", "access_point"),
    "DC9FDB": ("Ubiquiti", "access_point"),
    "FCECDA": ("Ubiquiti", "access_point"),
    "B4FBE4": ("Ubiquiti", "access_point"),
    "245A4C": ("Ubiquiti", "access_point"),
    "E063DA": ("Ubiquiti", "access_point"),
    "0418D6": ("Ubiquiti", "access_point"),
    "00156D": ("Ubiquiti", "access_point"),
    "E48D8C": ("Routerboard (Mikrotik)", "router"),
    "4C5E0C": ("Routerboard (Mikrotik)", "router"),
    "6C3B6B": ("Routerboard (Mikrotik)", "router"),
    "B869F4": ("Routerboard (Mikrotik)", "router"),
    "CC2DE0": ("Routerboard (Mikrotik)", "router"),
    "DC2C6E": ("Routerboard (Mikrotik)", "router"),
    "001C42": ("Aruba Networks", "access_point"),
    "6CF37F": ("Aruba Networks", "access_point"),
    "9C1C12": ("Aruba Networks", "access_point"),
    "50E549": ("TP-Link", None),
    "A42BB0": ("TP-Link", None),
    "E8DE27": ("TP-Link", None),
    "001D7E": ("Netgear", None),
    "0022A0": ("D-Link", None),

    # ========== Camera / DVR ==========
    "001BBB": ("Hikvision", "camera"),
    "BCAD28": ("Hikvision", "camera"),
    "C0510A": ("Hikvision", "camera"),
    "F84DFC": ("Hikvision", "camera"),
    "4CBD8F": ("Hikvision", "camera"),
    "4471B3": ("Hikvision", "camera"),
    "5CF207": ("Hikvision", "camera"),
    "90F0B8": ("Dahua", "camera"),
    "3CE36B": ("Dahua", "camera"),
    "FCAF6A": ("Dahua", "camera"),
    "A0BD1D": ("Dahua", "camera"),
    "508A06": ("Dahua", "camera"),
    "90B41F": ("Intelbras", None),   # Intelbras: camera, nvr, REP, fone, roteador
    "50DE19": ("Intelbras", None),
    "C8C750": ("Intelbras", None),
    "E8B4C8": ("Intelbras", None),
    "001542": ("Vivotek", "camera"),
    "A4AE12": ("Vivotek", "camera"),
    "00408C": ("Axis", "camera"),
    "ACCC8E": ("Axis", "camera"),

    # ========== Firewall ==========
    "90F652": ("Fortinet", "firewall"),
    "001E81": ("Fortinet", "firewall"),
    "08BE09": ("Fortinet", "firewall"),
    "E45D37": ("Fortinet", "firewall"),
    "001F82": ("Sophos", "firewall"),
    "00005E": ("Sophos", "firewall"),
    "001AEF": ("WatchGuard", "firewall"),
    "0017C5": ("SonicWall", "firewall"),

    # ========== Smartphone / tablet / notebook pessoal ==========
    # Apple tem *muitos* OUIs (centenas). Lista os mais comuns.
    "00256C": ("Apple", "smartphone"),
    "0023DF": ("Apple", "smartphone"),
    "002608": ("Apple", "smartphone"),
    "001451": ("Apple", "smartphone"),
    "0026B0": ("Apple", "smartphone"),
    "001EC2": ("Apple", "smartphone"),
    "001FF3": ("Apple", "smartphone"),
    "0021E9": ("Apple", "smartphone"),
    "002241": ("Apple", "smartphone"),
    "002332": ("Apple", "smartphone"),
    "0025BC": ("Apple", "smartphone"),
    "A4C361": ("Apple", "smartphone"),
    "BCC810": ("Apple", "smartphone"),
    "D0E140": ("Apple", "smartphone"),
    "F0F61C": ("Apple", "smartphone"),
    "0023F8": ("Samsung Electronics", "smartphone"),
    "001377": ("Samsung Electronics", "smartphone"),
    "001A8A": ("Samsung Electronics", "smartphone"),
    "001D25": ("Samsung Electronics", "smartphone"),
    "0023C2": ("Samsung Electronics", "smartphone"),
    "002454": ("Samsung Electronics", "smartphone"),
    "AC5F3E": ("Samsung Electronics", "smartphone"),
    "E85B5B": ("Samsung Electronics", "smartphone"),
    "F49F54": ("Xiaomi", "smartphone"),
    "500B32": ("Xiaomi", "smartphone"),
    "646E97": ("Xiaomi", "smartphone"),
    "A086C6": ("Xiaomi", "smartphone"),
    "FC6482": ("Motorola Mobility", "smartphone"),
    "A4F933": ("Motorola Mobility", "smartphone"),

    # ========== VoIP ==========
    "001565": ("Yealink", "voip"),
    "80511F": ("Yealink", "voip"),
    "249AD8": ("Yealink", "voip"),
    "000B82": ("Grandstream", "voip"),
    "C074AD": ("Grandstream", "voip"),
    "001F9F": ("Polycom", "voip"),
    "00047E": ("Polycom", "voip"),
    "48256D": ("Polycom", "voip"),

    # ========== Raspberry Pi ==========
    "B827EB": ("Raspberry Pi Foundation", "raspberry_pi"),
    "DCA632": ("Raspberry Pi Foundation", "raspberry_pi"),
    "E45F01": ("Raspberry Pi Foundation", "raspberry_pi"),
    "28CDC1": ("Raspberry Pi Foundation", "raspberry_pi"),
    "D83ADD": ("Raspberry Pi Foundation", "raspberry_pi"),
    "2CCF67": ("Raspberry Pi Foundation", "raspberry_pi"),

    # ========== Controle de acesso / REP ==========
    "0003F4": ("Topdata", "access_control"),
    "A0133B": ("Henry Equipamentos", "access_control"),
    "001F54": ("Control iD", "access_control"),
    "5C66D8": ("Control iD", "access_control"),
    "0017FC": ("ZKTeco", "access_control"),

    # ========== NAS ==========
    "0011322": ("Synology", "nas"),
    "001132": ("Synology", "nas"),
    "001D0F": ("QNAP", "nas"),
    "245EBE": ("QNAP", "nas"),

    # ========== Hypervisor / VM (pra marcar como server quando aparecer) ==========
    "005056": ("VMware", "server"),
    "000C29": ("VMware", "server"),
    "001C14": ("VMware", "server"),
    "080027": ("Oracle VirtualBox", "server"),
    "00163E": ("Xen Project", "server"),
    "5254": ("QEMU/KVM", "server"),
}


# ---------------------------------------------------------------- HELPERS

_MAC_RE = re.compile(r"[0-9A-Fa-f]{2}")


def normalize_mac(mac: str) -> str:
    """Normaliza MAC pra MAIUSCULO sem separador (12 chars hex). '' se invalido."""
    if not mac:
        return ""
    bytes_ = _MAC_RE.findall(mac)
    if len(bytes_) != 6:
        return ""
    return "".join(bytes_).upper()


def oui_of(mac: str) -> str:
    """Primeiros 3 bytes do MAC (6 chars hex, uppercase)."""
    n = normalize_mac(mac)
    return n[:6] if n else ""


def lookup_vendor(mac: str) -> tuple[str, str | None] | None:
    """Devolve (vendor_name, suggested_class) ou None se desconhecido.

    Ordem de consulta:
      1) OUI_DB hardcoded (tem categoria sugerida pros mais comuns)
      2) Cache IEEE (baixado on-demand, sem categoria sugerida)
    """
    oui = oui_of(mac)
    if not oui:
        return None
    # 1) base curada (com categoria)
    hit = OUI_DB.get(oui)
    if hit:
        return hit
    # 2) base IEEE (so vendor)
    vendor = _ieee_lookup(oui)
    if vendor:
        return (vendor, None)
    return None


# ---------------------------------------------------------------- IEEE cache
#
# Baixa o CSV oficial do IEEE (~4 MB, ~50k OUIs) na primeira execucao e cacheia
# em DATA_DIR/oui_cache.csv. Regenera a cada 7 dias se tiver internet; se nao
# tiver, mantem o cache velho.

_IEEE_OUI_URL = "https://standards-oui.ieee.org/oui/oui.csv"
_IEEE_CACHE_FILE: Path | None = None  # setado por init_ieee_cache()
_IEEE_MAX_AGE_SEC = 7 * 86400          # 7 dias
_IEEE_DB: dict[str, str] = {}
_IEEE_LOADED = False
_IEEE_LOCK = threading.Lock()


def init_ieee_cache(data_dir: Path) -> None:
    """Chamado pelo app.py no startup. Dispara download em background se
    cache nao existe ou esta muito antigo. Nao bloqueia o startup do servidor."""
    global _IEEE_CACHE_FILE
    _IEEE_CACHE_FILE = data_dir / "oui_cache.csv"
    threading.Thread(target=_refresh_ieee_cache_if_needed, daemon=True).start()


def _refresh_ieee_cache_if_needed() -> None:
    """Thread background: download IEEE se cache velho/inexistente, depois
    carrega na memoria."""
    if not _IEEE_CACHE_FILE:
        return
    needs_download = True
    if _IEEE_CACHE_FILE.exists():
        age = time.time() - _IEEE_CACHE_FILE.stat().st_mtime
        if age < _IEEE_MAX_AGE_SEC:
            needs_download = False
            log.info("OUI cache IEEE OK (idade %.1fh)", age / 3600)
    if needs_download:
        data = _download_ieee_bytes()
        if data:
            tmp = _IEEE_CACHE_FILE.with_suffix(".tmp")
            tmp.write_bytes(data)
            tmp.replace(_IEEE_CACHE_FILE)
            log.info("OUI IEEE baixado: %d bytes", len(data))
        elif not _IEEE_CACHE_FILE.exists():
            return
    _load_ieee_cache()


def _download_ieee_bytes() -> bytes | None:
    """Baixa o OUI do IEEE. Em ambiente corporativo com proxy/firewall que
    faz TLS inspection (certificado self-signed), o SSL verify falha. Nesse
    caso, cai pra modo sem verificacao com WARNING claro no log.

    Retorna bytes do conteudo ou None se falhou totalmente."""
    log.info("Baixando OUI do IEEE: %s", _IEEE_OUI_URL)
    req = urllib.request.Request(
        _IEEE_OUI_URL,
        headers={"User-Agent": "Fms247/1.9.2 (+LAN monitoring)"},
    )
    # Tentativa 1: SSL com verificacao padrao
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.read()
    except urllib.error.URLError as e:
        reason_str = str(getattr(e, "reason", e))
        if "CERTIFICATE_VERIFY_FAILED" not in reason_str and "SSL" not in reason_str:
            log.warning("Falha ao baixar OUI do IEEE (%s). Usando cache antigo "
                        "ou lista hardcoded apenas.", e)
            return None
        log.warning(
            "SSL verify falhou (provavel proxy corporativo com TLS inspection). "
            "Tentando sem verificacao de certificado. Se isso incomoda, baixe "
            "manualmente oui.csv e copie para C:\\ProgramData\\Fms247\\oui_cache.csv."
        )
    except Exception as e:
        log.warning("Falha ao baixar OUI do IEEE (%s).", e)
        return None

    # Tentativa 2: sem verificacao SSL
    try:
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        with urllib.request.urlopen(req, timeout=30, context=ctx) as r:
            data = r.read()
        log.warning("Download OUI IEEE OK via SSL sem verificacao (proxy corporativo).")
        return data
    except Exception as e:
        log.warning("Falha mesmo sem verificacao SSL: %s. Usando cache antigo "
                    "ou lista hardcoded apenas.", e)
        return None


def _load_ieee_cache() -> None:
    """Parse do CSV do IEEE pro dict em memoria. Idempotente."""
    global _IEEE_LOADED
    if not _IEEE_CACHE_FILE or not _IEEE_CACHE_FILE.exists():
        return
    try:
        count = 0
        with _IEEE_CACHE_FILE.open("r", encoding="utf-8", errors="replace") as f:
            reader = csv.DictReader(f)
            # Colunas IEEE: Registry, Assignment, Organization Name, Organization Address
            for row in reader:
                assignment = (row.get("Assignment") or "").strip().upper()
                org = (row.get("Organization Name") or "").strip()
                if not assignment or not org:
                    continue
                # Normaliza assignment: "00-50-56" ou "005056" viram "005056"
                oui = re.sub(r"[^0-9A-F]", "", assignment)[:6]
                if len(oui) == 6:
                    _IEEE_DB[oui] = org
                    count += 1
        _IEEE_LOADED = True
        log.info("OUI IEEE carregado: %d entries", count)
    except Exception as e:
        log.exception("Falha ao parsear OUI cache: %s", e)


def _ieee_lookup(oui: str) -> str:
    """Consulta o cache IEEE. Garante que o cache foi carregado se existir."""
    global _IEEE_LOADED
    if not _IEEE_LOADED and _IEEE_CACHE_FILE and _IEEE_CACHE_FILE.exists():
        with _IEEE_LOCK:
            if not _IEEE_LOADED:
                _load_ieee_cache()
    return _IEEE_DB.get(oui, "")


def refresh_ieee_cache_now() -> dict:
    """Forca re-download do OUI do IEEE. Usa o mesmo fallback SSL do background.
    Retorna metadata (sucesso, idade do cache, numero de entries)."""
    global _IEEE_DB, _IEEE_LOADED
    if not _IEEE_CACHE_FILE:
        return {"ok": False, "error": "cache nao inicializado"}
    data = _download_ieee_bytes()
    if not data:
        return {"ok": False, "error": "Falha no download. Veja logs em "
                "C:\\ProgramData\\Fms247\\logs\\fms-*.log pra detalhes. "
                "Alternativa: baixe oui.csv manualmente de "
                "https://standards-oui.ieee.org/oui/oui.csv e copie pra "
                "C:\\ProgramData\\Fms247\\oui_cache.csv"}
    try:
        tmp = _IEEE_CACHE_FILE.with_suffix(".tmp")
        tmp.write_bytes(data)
        tmp.replace(_IEEE_CACHE_FILE)
        _IEEE_DB = {}
        _IEEE_LOADED = False
        _load_ieee_cache()
        return {"ok": True, "bytes": len(data), "entries": len(_IEEE_DB)}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def ieee_cache_info() -> dict:
    """Info do estado do cache IEEE pra UI."""
    if not _IEEE_CACHE_FILE:
        return {"present": False, "entries": 0}
    info: dict = {"present": _IEEE_CACHE_FILE.exists(), "entries": len(_IEEE_DB)}
    if _IEEE_CACHE_FILE.exists():
        info["age_sec"] = int(time.time() - _IEEE_CACHE_FILE.stat().st_mtime)
        info["size_bytes"] = _IEEE_CACHE_FILE.stat().st_size
    return info


# ---------------------------------------------------------------- ARP

def get_mac_for_ip(ip: str) -> str:
    """Resolve MAC do IP usando ARP do sistema. '' se nao encontrou."""
    if not ip:
        return ""
    try:
        if _WINDOWS:
            r = subprocess.run(
                ["arp", "-a", ip],
                capture_output=True, text=True, timeout=5,
            )
            # Formato: "  192.168.2.25     aa-bb-cc-dd-ee-ff     dinamico"
            # O IP pode aparecer em qualquer linha, procura MAC na linha do IP
            for line in r.stdout.splitlines():
                if ip in line:
                    m = re.search(r"([0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}", line)
                    if m:
                        return m.group(0).upper().replace("-", ":")
        else:
            # Linux: /proc/net/arp
            with open("/proc/net/arp") as f:
                next(f)  # skip header
                for line in f:
                    parts = line.split()
                    if parts and parts[0] == ip:
                        mac = parts[3]
                        if mac != "00:00:00:00:00:00":
                            return mac.upper()
    except Exception as e:
        log.debug("get_mac_for_ip(%s): %s", ip, e)
    return ""

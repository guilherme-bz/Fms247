"""
Fms247 - Descoberta de rede.
Ping sweep + reverse DNS + TCP probe nas portas Windows tipicas.
"""

import ipaddress
import logging
import socket
import subprocess
import concurrent.futures
import platform
import threading
from datetime import datetime

log = logging.getLogger("fms.scanner")

WINDOWS = platform.system() == "Windows"

# Portas tipicas de maquina Windows - ajuda a filtrar impressoras/CLPs/etc
WINDOWS_PORTS = (135, 445, 3389)

# Portas de impressora de rede:
#   9100 = RAW/JetDirect (padrao HP, Kyocera, Xerox, Lexmark)
#    631 = IPP (CUPS, Brother, Epson)
#    515 = LPD (antigo mas ainda comum)
PRINTER_PORTS = (9100, 631, 515)

# Marcadores no hostname (reverse DNS) que indicam impressora
PRINTER_NAME_HINTS = (
    "print", "hp", "lexmark", "kyocera", "xerox", "epson", "brother",
    "zebra", "canon", "ricoh", "samsung-print", "impressora", "brw", "brn",
)


# ---------------------------------------------------------------- CATEGORIAS
#
# Catalogo central de classificacoes. Serve pra:
#   - UI (dashboard + host_html): lista de options, chips, icones
#   - scanner.classify_by_name(): heuristica por palavra-chave no hostname
#   - app.py: validacao e tratamento especial (pra "network devices" o source
#     vem de hosts.status direto, sem agente/WMI)
#
# "hints" sao casados como substring case-insensitive no hostname. Primeiro
# match na ordem desta lista ganha, entao coloque os mais especificos primeiro
# (ex: 'fortigate' antes de 'fw-' generico).
CLASSIFICATION_HINTS = [
    # (key,          hints de hostname)
    # Ordem importa: primeiro match ganha. Coloque categorias mais ESPECIFICAS
    # (DVR antes de camera, raspberry antes de outros wildcards) no inicio.
    ("printer",      PRINTER_NAME_HINTS),
    ("firewall",     ("fortigate", "sophos", "pfsense", "firewall", "fw-", "fw_", "watchguard", "sonicwall", "paloalto")),
    ("access_point", ("unifi", "ap-", "ap_", "-ap-", "aruba-ap", "mikrotik-ap", "cisco-ap", "ruckus", "wifi-")),
    ("router",       ("router", "mikrotik-rb", "rb-mk", "edgerouter", "gw-", "gateway", "roteador")),
    ("switch",       ("switch", "sw-", "sw_", "-sw-", "catalyst", "juniper-ex")),
    ("nas",          ("syno", "synology", "qnap", "nas-", "truenas", "freenas", "storage-")),
    # DVR/NVR tem que vir ANTES de camera (DVR grava, camera e o dispositivo).
    # Padroes comuns: "DVR-RECEP-01", "NVR-ESTOQUE", "nvr_01", "gravador-cftv".
    # Nao casa "dvr" sozinho pra evitar falsos positivos.
    ("dvr",          ("dvr-", "dvr_", "nvr-", "nvr_", "-dvr-", "-nvr-", "gravador", "hikvision-nvr", "intelbras-dvr", "dahua-nvr", "nvr0", "dvr0")),
    # Controle de acesso (REP/ponto, facial, biometrico, catraca). Fica ANTES
    # de camera porque modelos de acesso da Intelbras/Hikvision carregam o
    # nome do fabricante e cairiam em camera primeiro (ex: "intelbras-ss-7540"
    # bateria com "intelbras" generico).
    ("access_control", (
        # Relogio de ponto / REP
        "rep-", "rep_", "relogio-ponto", "relogioponto", "ponto-", "ponto_",
        # Facial / biometrico / catraca
        "facial", "biometric", "biometrico", "catraca", "catr-",
        # Modelos especificos (precedem genericos "intelbras"/"hikvision" de camera)
        "intelbras-ss", "intelbras-mf", "intelbras-rep", "intelbras-id",
        "hikvision-k1t", "k1t-", "k2g-", "minmoe", "ds-k",
        # Fabricantes de REP/acesso
        "topdata", "inner-rep",
        "control-id", "idflex", "idface", "idblock", "controlid",
        "zkteco", "face800", "zk-",
        "dimep", "henry-prisma", "prisma-mt", "primme",
        "madis", "md-rep",
    )),
    ("camera",       ("cam-", "cam_", "camera", "cctv", "hikvision", "dahua", "intelbras", "vivotek")),
    ("voip",         ("ip-phone", "ipphone", "yealink", "grandstream", "voip", "-sip-", "cisco-spa")),
    ("smartphone",   ("iphone", "ipad", "android", "galaxy-", "moto-g", "xiaomi-")),
    # Raspberry Pi: hostname default do Raspberry Pi OS eh "raspberrypi".
    # Tambem comum: "rpi-01", "raspi-signage", etc. Pi roda Linux, entao nao
    # aparece com portas Windows e nao casa com workstation por default.
    ("raspberry_pi", ("raspberrypi", "raspi", "rpi-", "rpi_", "-rpi-", "raspberry", "pi-")),
]

# Conjunto de categorias tratadas como "dispositivos de rede" - sem agente/WMI,
# so ping. O endpoint /api/host/<name>/overview deriva source de hosts.status
# diretamente pra essas (ver app.py).
NETWORK_DEVICE_CLASSES = {
    "printer", "switch", "router", "firewall", "access_point",
    "nas", "camera", "dvr", "access_control", "voip", "smartphone",
    "raspberry_pi", "iot",
}


def classify_by_name(hostname: str, is_printer_port: bool = False, is_windows_port: bool = False,
                     vendor_class: str | None = None) -> str | None:
    """Heuristica de classificacao por hostname + portas + MAC vendor.

    Retorna a key da categoria ou None se nenhuma bateu. Precedencia:
      1) Portas de impressora abertas  -> printer (sinal mais forte)
      2) Hostname + vendor COMBINADOS  -> ex: vendor Apple + hostname iphone
      3) Hostname sozinho (hint)
      4) Vendor sozinho (ex: OUI Hikvision sem outro sinal -> camera)
      5) Portas Windows abertas        -> workstation (o AD refina pra server)
    """
    hn = (hostname or "").lower()
    if is_printer_port:
        return "printer"
    # 2) Hostname wins quando definido (mais informacao explicita que o OUI)
    for key, hints in CLASSIFICATION_HINTS:
        for h in hints:
            if h in hn:
                return key
    # 4) Vendor sozinho: OUI especifico implica classe (ex: Hikvision = camera,
    #    Raspberry Pi = raspberry_pi). Ignora vendor_class=None (ex: Cisco faz
    #    switch/router/AP/fone - nao decide sozinho).
    if vendor_class:
        return vendor_class
    if is_windows_port:
        return "workstation"
    return None


def ping(ip: str, timeout: int = 1) -> bool:
    """Ping ICMP. Retorna True se o host respondeu."""
    if WINDOWS:
        cmd = ["ping", "-n", "1", "-w", str(timeout * 1000), ip]
    else:
        cmd = ["ping", "-c", "1", "-W", str(timeout), ip]
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=timeout + 1)
        return r.returncode == 0
    except Exception:
        return False


def reverse_dns(ip: str) -> str:
    """Resolve hostname via DNS reverso."""
    try:
        return socket.gethostbyaddr(ip)[0]
    except Exception:
        return ""


def tcp_probe(ip: str, port: int, timeout: float = 0.8) -> bool:
    """Testa se uma porta TCP esta aceita."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(timeout)
        result = s.connect_ex((ip, port))
        s.close()
        return result == 0
    except Exception:
        return False


def looks_like_windows(ip: str) -> bool:
    """Qualquer uma das portas Windows aberta sugere PC/servidor Windows."""
    for port in WINDOWS_PORTS:
        if tcp_probe(ip, port):
            return True
    return False


def looks_like_printer(ip: str, hostname: str = "") -> bool:
    """Heuristica: porta de impressao aberta OU hostname com palavra-chave.

    A porta 9100 e a mais confiavel (impressoras de rede raramente estao sem).
    O nome ajuda quando a impressora bloqueou todas as portas de printing.
    """
    hn = (hostname or "").lower()
    if any(hint in hn for hint in PRINTER_NAME_HINTS):
        return True
    for port in PRINTER_PORTS:
        if tcp_probe(ip, port):
            return True
    return False


def probe_host(ip: str) -> dict | None:
    """Sonda um IP completo: ping + DNS + porta + ARP (MAC + vendor).
    Retorna None se morto.

    Importante: get_mac_for_ip depende de ter rolado ping recentemente no IP
    (o SO popula a ARP a partir do ARP request que o ping provoca). O fluxo
    aqui garante isso - ping antes, consulta ARP depois.
    """
    if not ping(ip):
        return None
    hostname = reverse_dns(ip)
    # ARP lookup (so hosts na mesma subnet - ARP nao atravessa roteador)
    try:
        import mac_vendor
        mac = mac_vendor.get_mac_for_ip(ip)
        vinfo = mac_vendor.lookup_vendor(mac) if mac else None
    except Exception:
        mac, vinfo = "", None
    vendor_name = vinfo[0] if vinfo else ""
    vendor_class = vinfo[1] if vinfo else None
    return {
        "ip":            ip,
        "hostname":      hostname,
        "mac":           mac,
        "vendor":        vendor_name,
        "vendor_class":  vendor_class,
        "is_windows":    looks_like_windows(ip),
        "is_printer":    looks_like_printer(ip, hostname),
        "ts":            datetime.utcnow().isoformat(),
    }


def sweep_subnet(cidr: str, max_workers: int = 50) -> list[dict]:
    """Varre uma subnet /24 (ou outra) em paralelo e devolve os vivos."""
    try:
        net = ipaddress.ip_network(cidr, strict=False)
    except ValueError:
        log.error("Subnet invalida: %s", cidr)
        return []

    alive = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = {pool.submit(probe_host, str(ip)): str(ip) for ip in net.hosts()}
        for fut in concurrent.futures.as_completed(futures):
            result = fut.result()
            if result:
                alive.append(result)
    return alive


def scan_all(subnets: list[str]) -> list[dict]:
    """Executa descoberta em varias subnets e devolve a uniao dos hosts vivos."""
    all_hosts = []
    for cidr in subnets:
        cidr = cidr.strip()
        if not cidr:
            continue
        log.info("Varrendo %s...", cidr)
        hosts = sweep_subnet(cidr)
        log.info("  %d hosts vivos em %s", len(hosts), cidr)
        all_hosts.extend(hosts)
    return all_hosts


class ScanState:
    """Estado compartilhado de uma varredura em andamento (pra API de status)."""
    def __init__(self):
        self.lock = threading.Lock()
        self.running = False
        self.started_at = None
        self.progress = 0
        self.total = 0
        self.message = "ocioso"
        self.last_result = {"hosts_total": 0, "hosts_new": 0, "duration_sec": 0}

    def start(self, total: int):
        with self.lock:
            self.running = True
            self.started_at = datetime.utcnow()
            self.progress = 0
            self.total = total
            self.message = "varrendo rede"

    def set_progress(self, n: int, msg: str = ""):
        with self.lock:
            self.progress = n
            if msg:
                self.message = msg

    def finish(self, hosts_total: int, hosts_new: int):
        with self.lock:
            self.running = False
            self.message = "finalizado"
            dur = (datetime.utcnow() - self.started_at).total_seconds() if self.started_at else 0
            self.last_result = {
                "hosts_total": hosts_total,
                "hosts_new":   hosts_new,
                "duration_sec": round(dur, 1),
            }

    def snapshot(self) -> dict:
        with self.lock:
            return {
                "running":    self.running,
                "started_at": self.started_at.isoformat() if self.started_at else None,
                "progress":   self.progress,
                "total":      self.total,
                "message":    self.message,
                "last_result": dict(self.last_result),
            }

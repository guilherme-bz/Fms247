"""
Fms247 - Autodiscovery via UDP broadcast.

Como funciona:
  - Agent manda UDP broadcast em 255.255.255.255:9101 com payload b"FMS247?"
  - Server (este modulo) escuta a porta 9101, responde com
    b"FMS247|http://<meu_ip>:9100" pro endereco do remetente (unicast de volta)
  - Agent le a resposta, extrai a URL, salva no proprio config.ini

Por que isso em vez de pedir URL no install:
  - Install do agent fica silent-friendly (deploy em massa via GPO/MSI sem UI)
  - Funciona mesmo quando IP do server muda (DHCP), pois agent redescobre
    quando conexao atual falha com NameResolutionError/ConnectionRefused.
  - Nao depende de DNS/mDNS - broadcast resolve subnets locais sem config.

Limites:
  - So funciona na mesma subnet (broadcast nao atravessa router por padrao).
    Se o server esta em outra VLAN/rede, agent cai no fallback do config.ini
    manual (URL padrao ou editada pelo admin).
  - Nao criptografado - qualquer host na LAN pode anunciar "sou Fms247".
    Risco baixo: agent protege o enroll com token, e um impostor so pode
    receber metricas, nao injetar comando. Em rede nao confiavel, desabilite
    discovery via config DISCOVERY_ENABLED=0 ou firewall na porta 9101.
"""
from __future__ import annotations
import logging
import socket
import threading
from typing import Optional

log = logging.getLogger("fms247.discovery")

DISCOVERY_PORT = 9101
DISCOVERY_MAGIC_REQUEST = b"FMS247?"
DISCOVERY_MAGIC_PREFIX  = b"FMS247|"


def _detect_server_ip() -> str:
    """Descobre o IP local principal (o que seria usado pra alcancar a internet).
    Truque classico: cria UDP socket "pra Google DNS" sem mandar nada - o OS
    atribui o IP de saida e a gente le ele. Nao abre conexao de verdade.
    Fallback: hostname resolvido. Ultimo fallback: 127.0.0.1 (uso local).
    """
    # 1. UDP peek
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            if ip and not ip.startswith("127."):
                return ip
        finally:
            s.close()
    except OSError:
        pass
    # 2. hostname (pode dar 127.0.1.1 em alguns Linux, por isso fica no final)
    try:
        host = socket.gethostname()
        ip = socket.gethostbyname(host)
        if ip and not ip.startswith("127."):
            return ip
    except OSError:
        pass
    # 3. loopback
    return "127.0.0.1"


def _format_reply(server_port: int) -> bytes:
    """Monta o payload da resposta: b"FMS247|http://<ip>:<porta>" """
    ip = _detect_server_ip()
    url = f"http://{ip}:{server_port}"
    return DISCOVERY_MAGIC_PREFIX + url.encode("ascii")


def _discovery_loop(server_port: int, bind_port: int, stop_event: threading.Event) -> None:
    """Loop principal do listener UDP. Roda em thread daemon."""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        # Permite reusar a porta (restart sem TIME_WAIT travar)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        # Precisa SO_BROADCAST pra RECEBER broadcasts tambem (nao so mandar)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        sock.bind(("", bind_port))
        # Timeout curto pra reagir a stop_event
        sock.settimeout(1.0)
        log.info("Discovery UDP listener up on 0.0.0.0:%d", bind_port)
    except OSError as e:
        log.error("Discovery nao pode subir: %s. Porta %d em uso?", e, bind_port)
        return

    while not stop_event.is_set():
        try:
            data, addr = sock.recvfrom(256)
        except socket.timeout:
            continue
        except OSError as e:
            log.warning("recvfrom erro: %s", e)
            continue
        # Payload esperado: exatamente b"FMS247?" (o resto e lixo)
        if data.strip() != DISCOVERY_MAGIC_REQUEST:
            log.debug("Discovery: pacote ignorado de %s (payload nao bate)", addr)
            continue
        try:
            reply = _format_reply(server_port)
            sock.sendto(reply, addr)
            log.info("Discovery: respondi %s -> %s", addr[0], reply.decode("ascii"))
        except OSError as e:
            log.warning("Discovery: falha mandando resposta pra %s: %s", addr, e)

    try:
        sock.close()
    except OSError:
        pass
    log.info("Discovery UDP listener parado.")


def start_discovery_server(server_port: int = 9100,
                           bind_port: int = DISCOVERY_PORT) -> threading.Event:
    """Sobe o listener em thread daemon. Retorna stop_event pra parar depois.

    server_port: a porta HTTP do Fms247 (o que vai no URL anunciado).
    bind_port:   a porta UDP a escutar (default 9101).
    """
    stop_event = threading.Event()
    th = threading.Thread(
        target=_discovery_loop,
        args=(server_port, bind_port, stop_event),
        name="fms247-discovery",
        daemon=True,
    )
    th.start()
    return stop_event

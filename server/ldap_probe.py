"""
Fms247 - Consulta LDAP ao Active Directory.
Lista todos os objetos 'computer' do dominio e devolve com OS, OU, ultimo logon.
"""

import logging
from datetime import datetime, timedelta

log = logging.getLogger("fms.ldap")

try:
    from ldap3 import Server, Connection, ALL, SUBTREE
    _LDAP_OK = True
except ImportError:
    _LDAP_OK = False
    log.warning("ldap3 nao instalado - consulta AD indisponivel")


# Timestamp Windows FILETIME (100ns desde 1601) -> datetime
_WIN_EPOCH = datetime(1601, 1, 1)


def _filetime_to_dt(ft):
    """Converte Windows FILETIME (int) para datetime UTC."""
    if ft is None or ft == 0 or (hasattr(ft, "__int__") and int(ft) == 0):
        return None
    try:
        return _WIN_EPOCH + timedelta(microseconds=int(ft) / 10)
    except Exception:
        return None


def _extract_ou(distinguished_name: str) -> str:
    """Pega a primeira OU do DN. Ex: CN=PC01,OU=Escritorio,DC=formato,DC=local -> OU=Escritorio"""
    if not distinguished_name:
        return ""
    parts = [p.strip() for p in distinguished_name.split(",")]
    for p in parts:
        if p.upper().startswith("OU="):
            return p
    return ""


def query_computers(server: str, domain: str, username: str, password: str, base_dn: str = None) -> list[dict]:
    """
    Faz bind no AD e devolve lista de computadores com hostname, os, ou, enabled.

    - server: 'dominio.local' ou 'dc01.dominio.local' ou 'ldap://10.0.0.1'
    - domain: 'dominio.local'
    - username: 'suporte' ou 'formato\\suporte' ou 'suporte@dominio.local'
    - password: senha em plaintext (ja veio decifrada do cofre)
    - base_dn:  'DC=formato,DC=local' (calculado do domain se nao informado)
    """
    if not _LDAP_OK:
        raise RuntimeError("ldap3 nao instalado - rodar 'pip install ldap3'")

    if base_dn is None:
        base_dn = ",".join(f"DC={p}" for p in domain.split("."))

    # Monta bind DN: prefere user@dominio (UPN), aceita DOMAIN\user
    if "\\" in username or "@" in username:
        bind_user = username
    else:
        bind_user = f"{username}@{domain}"

    srv_name = server if server else domain
    if not srv_name.startswith("ldap"):
        srv_name = f"ldap://{srv_name}"

    log.info("LDAP bind %s em %s", bind_user, srv_name)
    s = Server(srv_name, get_info=ALL)
    conn = Connection(s, user=bind_user, password=password, auto_bind=True)

    attrs = [
        "dNSHostName", "name", "operatingSystem", "operatingSystemVersion",
        "distinguishedName", "lastLogonTimestamp", "userAccountControl",
    ]
    conn.search(
        search_base=base_dn,
        search_filter="(objectCategory=computer)",
        search_scope=SUBTREE,
        attributes=attrs,
    )

    results = []
    for entry in conn.entries:
        uac = entry.userAccountControl.value if entry.userAccountControl else 0
        enabled = not (uac & 0x2)  # bit 2 = ACCOUNTDISABLE
        llt = entry.lastLogonTimestamp.value if entry.lastLogonTimestamp else None
        last_logon = _filetime_to_dt(llt)
        results.append({
            "hostname":   (entry.dNSHostName.value or entry.name.value or "").split(".")[0].upper(),
            "fqdn":       entry.dNSHostName.value or "",
            "os":         entry.operatingSystem.value or "",
            "os_version": entry.operatingSystemVersion.value or "",
            "ou":         _extract_ou(entry.distinguishedName.value or ""),
            "distinguished_name": entry.distinguishedName.value or "",
            "enabled":    enabled,
            "last_logon": last_logon.isoformat() if last_logon else None,
        })

    conn.unbind()
    log.info("LDAP: %d computadores retornados", len(results))
    return results


def classify_os(os_string: str) -> str:
    """Classifica o campo operatingSystem em server/workstation/unknown."""
    if not os_string:
        return "unknown"
    s = os_string.lower()
    if "server" in s:
        return "server"
    if "windows 10" in s or "windows 11" in s or "windows 7" in s:
        return "workstation"
    return "unknown"

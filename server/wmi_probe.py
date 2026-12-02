"""
Fms247 - Coleta WMI remota.
Usa 'wmi' + pywin32 para falar com qualquer PC Windows do dominio.
Coleta: CPU%, memoria, disco por volume, uptime, usuario logado.
"""

import logging
import platform
from datetime import datetime

log = logging.getLogger("fms.wmi")

_IS_WINDOWS = platform.system() == "Windows"

if _IS_WINDOWS:
    try:
        import wmi
        import pythoncom
        _WMI_OK = True
    except ImportError:
        _WMI_OK = False
        log.warning("wmi/pywin32 nao instalados - coleta WMI indisponivel")
else:
    _WMI_OK = False


def _connect(target: str, username: str, password: str):
    """Abre conexao WMI com o alvo. Credenciais no formato DOMAIN\\user ou user@domain."""
    if not _WMI_OK:
        raise RuntimeError("wmi/pywin32 nao instalados")
    pythoncom.CoInitialize()
    try:
        return wmi.WMI(
            computer=target,
            user=username,
            password=password,
            namespace="root/cimv2",
        )
    except Exception as e:
        raise RuntimeError(f"Falha de conexao WMI com {target}: {e}")


def collect(target: str, username: str, password: str) -> dict:
    """
    Coleta snapshot completo do alvo. Levanta excecao se falhar.

    Retorna dict com: cpu_pct, mem_used_bytes, mem_total_bytes, disks[],
    uptime_sec, user_logged, hostname, os.
    """
    c = _connect(target, username, password)
    data: dict = {
        "ts":           datetime.utcnow().isoformat(),
        "target":       target,
        "cpu_pct":      None,
        "cpu_model":    None,
        "cpu_cores":    None,
        "cpu_threads":  None,
        "mem_used_bytes":  None,
        "mem_total_bytes": None,
        "disks":        [],
        "uptime_sec":   None,
        "user_logged":  None,
        "hostname":     None,
        "os":           None,
    }

    # CPU %
    try:
        for proc in c.Win32_PerfFormattedData_PerfOS_Processor(Name="_Total"):
            data["cpu_pct"] = float(proc.PercentProcessorTime)
            break
    except Exception as e:
        log.debug("CPU falhou em %s: %s", target, e)

    # CPU identificacao (nome, cores, threads) via Win32_Processor + fallback
    # pro registro remoto. Resolve o caso dos agentes antigos que nao enviavam
    # cpu_model, maquinas sem agente, E o caso especifico das CPUs AMD que
    # historicamente retornam Win32_Processor.Name vazio em alguns Windows.
    try:
        cpu_names   = []
        cpu_cores   = 0
        cpu_threads = 0
        for cpu in c.Win32_Processor():
            if cpu.Name:
                nm = " ".join(str(cpu.Name).split())
                if nm:
                    cpu_names.append(nm)
            if cpu.NumberOfCores:
                cpu_cores += int(cpu.NumberOfCores)
            if cpu.NumberOfLogicalProcessors:
                cpu_threads += int(cpu.NumberOfLogicalProcessors)
        if cpu_names:
            unicos = list(dict.fromkeys(cpu_names))
            data["cpu_model"] = " + ".join(unicos) if len(unicos) > 1 else unicos[0]
        if cpu_cores:
            data["cpu_cores"] = cpu_cores
        if cpu_threads:
            data["cpu_threads"] = cpu_threads
    except Exception as e:
        log.debug("Win32_Processor falhou em %s: %s", target, e)

    # Fallback: se Win32_Processor.Name veio vazio (comum em algumas AMD),
    # le o registro remoto via StdRegProv. HKLM\HARDWARE\DESCRIPTION\System\
    # CentralProcessor\0\ProcessorNameString e' a fonte canonica.
    if not data.get("cpu_model"):
        try:
            reg_name = _read_remote_registry_string(
                c, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0",
                "ProcessorNameString",
            )
            if reg_name:
                data["cpu_model"] = " ".join(reg_name.split())
                log.info("CPU name via registro remoto em %s: %s",
                         target, data["cpu_model"])
        except Exception as e:
            log.debug("Registro remoto da CPU falhou em %s: %s", target, e)

    # Memoria + hostname + usuario + uptime + OS
    try:
        for cs in c.Win32_ComputerSystem():
            data["hostname"]    = str(cs.Name).upper() if cs.Name else target.upper()
            data["user_logged"] = str(cs.UserName) if cs.UserName else None
            if cs.TotalPhysicalMemory:
                data["mem_total_bytes"] = int(cs.TotalPhysicalMemory)
            break
    except Exception as e:
        log.debug("ComputerSystem falhou em %s: %s", target, e)

    try:
        for os in c.Win32_OperatingSystem():
            data["os"] = f"{os.Caption} {os.Version}" if os.Caption else None
            if os.FreePhysicalMemory and data["mem_total_bytes"]:
                free_bytes = int(os.FreePhysicalMemory) * 1024  # KB -> bytes
                data["mem_used_bytes"] = data["mem_total_bytes"] - free_bytes
            if os.LastBootUpTime:
                # Fms247 WMI: '20260825134500.000000+000'
                try:
                    boot = str(os.LastBootUpTime).split(".")[0]
                    boot_dt = datetime.strptime(boot, "%Y%m%d%H%M%S")
                    data["uptime_sec"] = int((datetime.now() - boot_dt).total_seconds())
                except Exception:
                    pass
            break
    except Exception as e:
        log.debug("OperatingSystem falhou em %s: %s", target, e)

    # Discos
    try:
        for d in c.Win32_LogicalDisk(DriveType=3):  # 3 = local disk
            if d.Size:
                size = int(d.Size)
                free = int(d.FreeSpace) if d.FreeSpace else 0
                data["disks"].append({
                    "name":        str(d.Caption or d.DeviceID or ""),
                    "total_bytes": size,
                    "free_bytes":  free,
                    "used_pct":    round((size - free) / size * 100, 1) if size else 0,
                })
    except Exception as e:
        log.debug("Discos falharam em %s: %s", target, e)

    return data


def _read_remote_registry_string(wmi_conn, key_path: str, value_name: str) -> str | None:
    """Le uma string do HKEY_LOCAL_MACHINE via StdRegProv (registry provider
    do WMI). Funciona remotamente desde que Remote Registry service esteja
    no host (habilitado por padrao no Windows com domain join).

    Namespace do StdRegProv e' root\\default - mas o wmi.WMI() do pywin32 ja
    conecta em root\\cimv2 e a maioria das implementacoes aceita StdRegProv
    ali tambem. Se der erro, retorna None sem explodir.
    """
    HKLM = 0x80000002
    try:
        # Tenta via namespace padrao (root\cimv2 - funciona no pywin32)
        prov = wmi_conn.StdRegProv
    except Exception:
        return None
    try:
        # GetStringValue retorna (rc, sValue). rc=0 e' sucesso.
        rc, s_value = prov.GetStringValue(
            hDefKey=HKLM,
            sSubKeyName=key_path,
            sValueName=value_name,
        )
        if rc == 0 and s_value:
            return str(s_value)
    except Exception as e:
        log.debug("StdRegProv.GetStringValue em %s\\%s: %s", key_path, value_name, e)
    return None


def list_services(target: str, username: str, password: str, prefix: str = "") -> list[dict]:
    """Lista servicos Windows, opcionalmente filtrando por prefixo no nome."""
    c = _connect(target, username, password)
    items = []
    try:
        for svc in c.Win32_Service():
            name = str(svc.Name or "")
            if prefix and not name.lower().startswith(prefix.lower()):
                continue
            items.append({
                "name":    name,
                "display": str(svc.DisplayName or ""),
                "state":   str(svc.State or ""),
                "start":   str(svc.StartMode or ""),
            })
    except Exception as e:
        log.debug("Servicos falharam em %s: %s", target, e)
    return items


def test_connection(target: str, username: str, password: str) -> tuple[bool, str]:
    """Teste rapido: tenta conectar e ler Win32_ComputerSystem.Name."""
    try:
        c = _connect(target, username, password)
        for cs in c.Win32_ComputerSystem():
            name = str(cs.Name) if cs.Name else target
            return True, f"OK ({name})"
        return True, "OK"
    except Exception as e:
        return False, str(e)[:200]

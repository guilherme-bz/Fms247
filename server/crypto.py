"""
Fms247 - Cofre de credenciais via DPAPI.

Usa Windows CryptProtectData/CryptUnprotectData com escopo LOCAL_MACHINE,
amarrado ao servidor local. Um backup do blob restaurado em outra maquina nao decifra.
Fora do Windows (dev em Linux), faz fallback para XOR com chave fixa SOMENTE
para desenvolvimento - NUNCA usar em producao.
"""

import json
import logging
import platform
import os

log = logging.getLogger("fms.crypto")

_IS_WINDOWS = platform.system() == "Windows"

if _IS_WINDOWS:
    try:
        import win32crypt
        _DPAPI_OK = True
    except ImportError:
        _DPAPI_OK = False
        log.warning("pywin32 nao instalado - DPAPI indisponivel")
else:
    _DPAPI_OK = False


_DEV_KEY = b"formato-fms-dev-key-not-for-prod"


def _xor(data: bytes, key: bytes) -> bytes:
    """XOR simples apenas para DEV (Linux)."""
    return bytes(b ^ key[i % len(key)] for i, b in enumerate(data))


def encrypt(payload: dict) -> bytes:
    """Cifra um dicionario e devolve o blob."""
    plain = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    if _DPAPI_OK:
        return win32crypt.CryptProtectData(
            plain, "Fms247", None, None, None, 0x4  # CRYPTPROTECT_LOCAL_MACHINE
        )
    log.warning("Cifragem DEV (XOR) em uso - NAO usar em producao")
    return _xor(plain, _DEV_KEY)


def decrypt(blob: bytes) -> dict:
    """Decifra o blob e devolve o dicionario."""
    if _DPAPI_OK:
        _, plain = win32crypt.CryptUnprotectData(blob, None, None, None, 0x4)
        return json.loads(plain.decode("utf-8"))
    plain = _xor(blob, _DEV_KEY)
    return json.loads(plain.decode("utf-8"))


def mask_password(value: str) -> str:
    """Retorna uma versao mascarada para exibicao (nunca a senha real)."""
    if not value:
        return ""
    if len(value) <= 2:
        return "*" * len(value)
    return value[0] + "*" * (len(value) - 2) + value[-1]

"""Połączenie SSH z pomocnikiem ha-pve na Proxmoxie (klucz ograniczony do jednego skryptu)."""
from __future__ import annotations

import json
from typing import Any

import asyncssh


class PveError(Exception):
    pass


def new_key() -> tuple[str, str]:
    key = asyncssh.generate_private_key("ssh-ed25519", comment="home-assistant")
    return key.export_private_key().decode(), key.export_public_key().decode().strip()


def public_from_private(priv: str) -> str:
    return asyncssh.import_private_key(priv).export_public_key().decode().strip()


async def run(host: str, port: int, user: str, priv: str, cmd: str, timeout: float = 120) -> dict[str, Any]:
    try:
        key = asyncssh.import_private_key(priv)
        async with asyncssh.connect(host, port=port, username=user, client_keys=[key], known_hosts=None,
                                    connect_timeout=15) as conn:
            res = await conn.run(cmd, check=False, timeout=timeout)
    except (OSError, asyncssh.Error, TimeoutError) as err:
        raise PveError(str(err)) from err
    out = (res.stdout or "").strip().splitlines()
    for line in reversed(out):
        line = line.strip()
        if line.startswith("{"):
            try:
                return json.loads(line)
            except ValueError:
                break
    raise PveError(f"Nieoczekiwana odpowiedź: {(res.stdout or res.stderr or '')[:200]}")

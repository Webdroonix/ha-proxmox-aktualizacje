"""Proxmox – aktualizacje: sprawdzanie i instalacja aktualizacji Proxmox VE z Home Assistant."""
from __future__ import annotations

import asyncio
import logging
from datetime import timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import CHECK_HOURS, CONF_HOST, CONF_KEY, CONF_NOTIFY_HA, CONF_PHONES, CONF_PORT, CONF_USER, DOMAIN
from .ssh import PveError, run

_LOGGER = logging.getLogger(__name__)
PLATFORMS = [Platform.UPDATE, Platform.SENSOR, Platform.BINARY_SENSOR, Platform.BUTTON]


class PveCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(hass, _LOGGER, name=DOMAIN, update_interval=timedelta(hours=CHECK_HOURS))
        self.entry = entry
        self.status: dict[str, Any] = {}
        self._watch: asyncio.Task | None = None

    async def cmd(self, c: str, timeout: float = 180) -> dict[str, Any]:
        d = self.entry.data
        return await run(d[CONF_HOST], d[CONF_PORT], d[CONF_USER], d[CONF_KEY], c, timeout)

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            return await self.cmd("check", 300)
        except PveError as err:
            raise UpdateFailed(f"Proxmox: {err}") from err

    async def start_upgrade(self) -> None:
        res = await self.cmd("upgrade")
        if not res.get("started") and res.get("reason") != "already_running":
            raise PveError(str(res))
        self.status = {"running": True, "progress": 0, "log": []}
        self.async_update_listeners()
        if not self._watch or self._watch.done():
            self._watch = self.hass.async_create_background_task(self._follow(), f"{DOMAIN}_upgrade")

    async def _follow(self) -> None:
        """Co 10 s pobiera postęp, aż instalacja się skończy; potem sprawdza ponownie aktualizacje."""
        for _ in range(720):  # max 2 h
            await asyncio.sleep(10)
            try:
                self.status = await self.cmd("status", 60)
            except PveError as err:  # np. restart sshd w trakcie aktualizacji
                _LOGGER.debug("status: %s", err)
                continue
            self.async_update_listeners()
            if not self.status.get("running"):
                break
        await self.async_request_refresh()
        ok = self.status.get("exit_code") in (0, None)
        msg = ("Aktualizacja Proxmoxa zakończona ✅" if ok else f"Aktualizacja Proxmoxa zakończona z błędem (kod {self.status.get('exit_code')})")
        if self.data and self.data.get("reboot_required"):
            msg += " – potrzebny restart (nowe jądro). Kliknij „Uruchom ponownie Proxmox”, gdy będzie wygodnie."
        self.hass.bus.async_fire(f"{DOMAIN}_zakonczone", {"ok": ok, "wiadomosc": msg})
        opts = self.entry.options
        for phone in opts.get(CONF_PHONES, []):  # only the chosen people
            try:
                await self.hass.services.async_call("notify", phone, {
                    "title": "🖥️ Proxmox", "message": msg, "data": {"group": "proxmox", "tag": "proxmox_koniec"}})
            except Exception as err:  # a removed phone must not break the update flow
                _LOGGER.warning("Powiadomienie na %s nie wyszło: %s", phone, err)
        if opts.get(CONF_NOTIFY_HA, True):  # the HA bell is visible to every HA user
            from homeassistant.components import persistent_notification
            persistent_notification.async_create(self.hass, msg, title="Proxmox", notification_id=f"{DOMAIN}_koniec")


async def async_setup(hass: HomeAssistant, config) -> bool:
    """Udostępnia skrypt pomocnika, żeby Proxmox mógł go pobrać jednym poleceniem (curl)."""
    from pathlib import Path
    from homeassistant.components.http import StaticPathConfig
    if not hass.data.get(f"{DOMAIN}_helper"):
        await hass.http.async_register_static_paths([StaticPathConfig(
            "/proxmox_aktualizacje/ha-pve", str(Path(__file__).parent / "helper" / "ha-pve"), False)])
        hass.data[f"{DOMAIN}_helper"] = True
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    c = PveCoordinator(hass, entry)
    await c.async_config_entry_first_refresh()
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = c
    if c.data.get("upgrading"):
        c._watch = hass.async_create_background_task(c._follow(), f"{DOMAIN}_upgrade")
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if ok:
        c = hass.data[DOMAIN].pop(entry.entry_id)
        if c._watch:
            c._watch.cancel()
    return ok

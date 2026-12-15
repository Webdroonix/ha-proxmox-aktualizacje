"""Konfiguracja: adres Proxmoxa → klucz SSH → jedno polecenie do wklejenia w Shell Proxmoxa."""
from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers.network import NoURLAvailableError, get_url
from homeassistant.helpers.selector import SelectOptionDict, SelectSelector, SelectSelectorConfig, SelectSelectorMode

from .const import CONF_HOST, CONF_KEY, CONF_NOTIFY_HA, CONF_PHONES, CONF_PORT, CONF_USER, DOMAIN
from .ssh import PveError, new_key, run


class PveFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(entry: config_entries.ConfigEntry) -> config_entries.OptionsFlow:
        return PveOptions()

    def __init__(self) -> None:
        self.data: dict[str, Any] = {}
        self.pub = ""

    async def async_step_user(self, user_input=None):
        if user_input is not None:
            await self.async_set_unique_id(user_input[CONF_HOST])
            self._abort_if_unique_id_configured()
            priv, self.pub = await self.hass.async_add_executor_job(new_key)
            self.data = {**user_input, CONF_KEY: priv}
            return await self.async_step_klucz()
        return self.async_show_form(step_id="user", data_schema=vol.Schema({
            vol.Required(CONF_HOST): str, vol.Optional(CONF_PORT, default=22): int, vol.Optional(CONF_USER, default="root"): str}))

    def _command(self) -> str:
        try:
            base = get_url(self.hass, prefer_external=False)
        except NoURLAvailableError:
            base = "http://HOME-ASSISTANT:8123"
        return (f"curl -fsSL {base}/proxmox_aktualizacje/ha-pve -o /usr/local/bin/ha-pve && chmod 755 /usr/local/bin/ha-pve "
                f"&& mkdir -p /root/.ssh && echo 'command=\"/usr/local/bin/ha-pve\",restrict {self.pub}' >> /root/.ssh/authorized_keys "
                f"&& echo GOTOWE")

    async def _serve_helper(self) -> None:
        if self.hass.data.get(f"{DOMAIN}_helper"):
            return
        from pathlib import Path
        from homeassistant.components.http import StaticPathConfig
        try:
            await self.hass.http.async_register_static_paths([StaticPathConfig(
                "/proxmox_aktualizacje/ha-pve", str(Path(__file__).parent / "helper" / "ha-pve"), False)])
        except Exception:  # noqa: BLE001 – już zarejestrowane
            pass
        self.hass.data[f"{DOMAIN}_helper"] = True

    async def async_step_klucz(self, user_input=None):
        errors = {}
        await self._serve_helper()
        if user_input is not None:
            try:
                res = await run(self.data[CONF_HOST], self.data[CONF_PORT], self.data[CONF_USER], self.data[CONF_KEY], "check", 300)
                return self.async_create_entry(title=f"Proxmox {res.get('hostname') or self.data[CONF_HOST]}", data=self.data)
            except PveError:
                errors["base"] = "cannot_connect"
        return self.async_show_form(step_id="klucz", data_schema=vol.Schema({}), errors=errors,
                                    description_placeholders={"polecenie": self._command(), "host": self.data[CONF_HOST]})


class PveOptions(config_entries.OptionsFlow):
    """Who is told that an update finished: chosen phones and/or the HA bell (seen by every user)."""

    async def async_step_init(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        phones = sorted(s for s in self.hass.services.async_services().get("notify", {}) if s.startswith("mobile_app_"))
        o = self.config_entry.options
        return self.async_show_form(step_id="init", data_schema=vol.Schema({
            vol.Optional(CONF_PHONES, default=[p for p in o.get(CONF_PHONES, []) if p in phones]): SelectSelector(SelectSelectorConfig(
                options=[SelectOptionDict(value=p, label=p.removeprefix("mobile_app_").replace("_", " ")) for p in phones],
                multiple=True, mode=SelectSelectorMode.LIST)),
            vol.Optional(CONF_NOTIFY_HA, default=o.get(CONF_NOTIFY_HA, True)): bool,
        }))

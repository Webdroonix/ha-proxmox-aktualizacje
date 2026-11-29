from __future__ import annotations

from typing import Any

from homeassistant.components.update import UpdateEntity, UpdateEntityFeature
from homeassistant.exceptions import HomeAssistantError

from .const import DOMAIN
from .entity import PveEntity
from .ssh import PveError


async def async_setup_entry(hass, entry, add):
    add([PveUpdate(hass.data[DOMAIN][entry.entry_id])])


class PveUpdate(PveEntity, UpdateEntity):
    _attr_supported_features = UpdateEntityFeature.INSTALL | UpdateEntityFeature.PROGRESS | UpdateEntityFeature.RELEASE_NOTES
    _attr_title = "Proxmox VE"

    def __init__(self, c) -> None:
        super().__init__(c, "update", "Aktualizacja systemu")

    @property
    def installed_version(self) -> str | None:
        d = self.coordinator.data or {}
        return d.get("installed")

    @property
    def latest_version(self) -> str | None:
        d = self.coordinator.data or {}
        if self.in_progress:
            return d.get("latest")
        # inne pakiety niż pve-manager też się liczą jako aktualizacja
        if d.get("count") and d.get("latest") == d.get("installed"):
            return f"{d.get('installed')} (+{d.get('count')} pakietów)"
        return d.get("latest")

    @property
    def in_progress(self) -> bool:
        return bool(self.coordinator.status.get("running"))

    @property
    def update_percentage(self) -> int | None:
        return self.coordinator.status.get("progress") if self.in_progress else None

    @property
    def release_summary(self) -> str | None:
        d = self.coordinator.data or {}
        return f"{d.get('count', 0)} pakietów do aktualizacji ({d.get('pve_count', 0)} Proxmox)."

    async def async_release_notes(self) -> str | None:
        d = self.coordinator.data or {}
        rows = "\n".join(f"| {p['name']} | {p['old']} | **{p['new']}** |" for p in d.get("packages", []))
        reboot = "\n\n⚠️ Po instalacji potrzebny będzie restart (nowe jądro)." if any(p["name"].startswith(("proxmox-kernel", "pve-kernel")) for p in d.get("packages", [])) else ""
        return f"**{d.get('count', 0)} pakietów** do aktualizacji.{reboot}\n\n| Pakiet | Teraz | Nowa |\n|---|---|---|\n{rows}"

    async def async_install(self, version: str | None, backup: bool, **kwargs: Any) -> None:
        try:
            await self.coordinator.start_upgrade()
        except PveError as err:
            raise HomeAssistantError(f"Nie udało się uruchomić aktualizacji: {err}") from err

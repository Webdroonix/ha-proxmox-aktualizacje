from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_HOST, DOMAIN


class PveEntity(CoordinatorEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator, key: str, name: str) -> None:
        super().__init__(coordinator)
        e = coordinator.entry
        self._attr_unique_id = f"{e.entry_id}_{key}"
        self._attr_name = name
        host = e.data[CONF_HOST]
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, e.entry_id)}, manufacturer="Proxmox",
                                            name=f"Proxmox {(coordinator.data or {}).get('hostname') or host}",
                                            model="Proxmox VE – aktualizacje", configuration_url=f"https://{host}:8006/")

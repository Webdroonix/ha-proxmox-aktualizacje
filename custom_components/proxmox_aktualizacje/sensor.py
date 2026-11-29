from homeassistant.components.sensor import SensorEntity

from .const import DOMAIN
from .entity import PveEntity


async def async_setup_entry(hass, entry, add):
    c = hass.data[DOMAIN][entry.entry_id]
    add([Pending(c), Kernel(c)])


class Pending(PveEntity, SensorEntity):
    _attr_icon = "mdi:package-up"
    _attr_native_unit_of_measurement = "pakietów"

    def __init__(self, c):
        super().__init__(c, "pending", "Oczekujące aktualizacje")

    @property
    def native_value(self):
        return (self.coordinator.data or {}).get("count")

    @property
    def extra_state_attributes(self):
        d = self.coordinator.data or {}
        return {"proxmox": d.get("pve_count"), "pakiety": [p["name"] for p in d.get("packages", [])][:60],
                "instalacja": self.coordinator.status.get("running", False), "postep": self.coordinator.status.get("progress"),
                "log": self.coordinator.status.get("log", [])[-5:]}


class Kernel(PveEntity, SensorEntity):
    _attr_icon = "mdi:linux"

    def __init__(self, c):
        super().__init__(c, "kernel", "Jądro")

    @property
    def native_value(self):
        return (self.coordinator.data or {}).get("kernel_running")

    @property
    def extra_state_attributes(self):
        return {"najnowsze_zainstalowane": (self.coordinator.data or {}).get("kernel_newest")}

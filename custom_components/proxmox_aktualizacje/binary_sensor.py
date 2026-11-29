from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity

from .const import DOMAIN
from .entity import PveEntity


async def async_setup_entry(hass, entry, add):
    add([Reboot(hass.data[DOMAIN][entry.entry_id])])


class Reboot(PveEntity, BinarySensorEntity):
    _attr_device_class = BinarySensorDeviceClass.PROBLEM
    _attr_icon = "mdi:restart-alert"

    def __init__(self, c):
        super().__init__(c, "reboot", "Wymaga restartu")

    @property
    def is_on(self):
        return bool((self.coordinator.data or {}).get("reboot_required"))

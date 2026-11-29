from homeassistant.components.button import ButtonDeviceClass, ButtonEntity
from homeassistant.exceptions import HomeAssistantError

from .const import DOMAIN
from .entity import PveEntity
from .ssh import PveError


async def async_setup_entry(hass, entry, add):
    c = hass.data[DOMAIN][entry.entry_id]
    add([Check(c), Reboot(c)])


class Check(PveEntity, ButtonEntity):
    _attr_icon = "mdi:refresh"

    def __init__(self, c):
        super().__init__(c, "check", "Sprawdź aktualizacje")

    async def async_press(self):
        await self.coordinator.async_request_refresh()


class Reboot(PveEntity, ButtonEntity):
    _attr_device_class = ButtonDeviceClass.RESTART

    def __init__(self, c):
        super().__init__(c, "reboot_btn", "Uruchom ponownie Proxmox")

    async def async_press(self):
        try:
            await self.coordinator.cmd("reboot", 30)
        except PveError as err:
            raise HomeAssistantError(str(err)) from err

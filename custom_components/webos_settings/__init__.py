from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady

from .coordinator import WebOSSettingsCoordinator

DOMAIN = "webos_settings"
PLATFORMS = ["light", "select", "switch"]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    coordinator = WebOSSettingsCoordinator(hass, entry.data["tv_entity"])
    await coordinator.async_setup()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    entry.runtime_data.async_teardown()
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

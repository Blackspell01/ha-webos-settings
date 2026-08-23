from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .coordinator import WebOSSettingsCoordinator


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    async_add_entities([WebOSEyeComfort(entry.runtime_data)])


class WebOSEyeComfort(CoordinatorEntity[WebOSSettingsCoordinator], SwitchEntity):
    _attr_has_entity_name = True
    _attr_name = "Eye Comfort Mode"

    def __init__(self, coordinator: WebOSSettingsCoordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.tv_entity}_eyeComfortMode"

    @property
    def device_info(self):
        return self.coordinator.device_info

    @property
    def available(self) -> bool:
        return self.coordinator.available

    @property
    def is_on(self) -> bool:
        return self.coordinator.data.get("eyeComfortMode") == "on"

    async def async_turn_on(self, **kwargs) -> None:
        await self.coordinator.async_set_picture({"eyeComfortMode": "on"})

    async def async_turn_off(self, **kwargs) -> None:
        await self.coordinator.async_set_picture({"eyeComfortMode": "off"})

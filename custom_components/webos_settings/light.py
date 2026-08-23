from homeassistant.components.light import LightEntity, ColorMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .coordinator import WebOSSettingsCoordinator


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    async_add_entities([WebOSBacklight(entry.runtime_data)])


class WebOSBacklight(CoordinatorEntity[WebOSSettingsCoordinator], LightEntity):
    _attr_color_mode = ColorMode.BRIGHTNESS
    _attr_supported_color_modes = {ColorMode.BRIGHTNESS}
    _attr_has_entity_name = True
    _attr_name = "Backlight"

    def __init__(self, coordinator: WebOSSettingsCoordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.tv_entity}_backlight"

    @property
    def device_info(self):
        return self.coordinator.device_info

    @property
    def available(self) -> bool:
        return self.coordinator.available

    @property
    def is_on(self) -> bool:
        return int(self.coordinator.data.get("backlight", 0)) > 0

    @property
    def brightness(self) -> int | None:
        val = self.coordinator.data.get("backlight")
        if val is None:
            return None
        return round(int(val) * 255 / 100)

    async def async_turn_on(self, brightness=None, **kwargs) -> None:
        tv_val = round(brightness * 100 / 255) if brightness is not None else 50
        await self.coordinator.async_set_picture({"backlight": tv_val})

    async def async_turn_off(self, **kwargs) -> None:
        await self.coordinator.async_set_picture({"backlight": 0})

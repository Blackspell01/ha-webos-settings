from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .coordinator import WebOSSettingsCoordinator


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    coordinator = entry.runtime_data
    async_add_entities([
        WebOSPictureModeSelect(coordinator),
        WebOSPeakBrightnessSelect(coordinator),
        WebOSSoundSelect(coordinator),
    ])


class WebOSSelect(CoordinatorEntity[WebOSSettingsCoordinator], SelectEntity):
    _attr_has_entity_name = True
    _key: str

    def __init__(self, coordinator: WebOSSettingsCoordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.tv_entity}_{self._key}"

    @property
    def device_info(self):
        return self.coordinator.device_info

    @property
    def available(self) -> bool:
        return self.coordinator.available

    @property
    def current_option(self) -> str | None:
        return self.coordinator.data.get(self._key)

    async def async_select_option(self, option: str) -> None:
        await self.coordinator.async_set_picture({self._key: option})


class WebOSPictureModeSelect(WebOSSelect):
    _attr_name = "Picture Mode"
    _key = "pictureMode"

    @property
    def options(self) -> list[str]:
        return self.coordinator.picture_modes


class WebOSPeakBrightnessSelect(WebOSSelect):
    _attr_name = "Peak Brightness"
    _key = "peakBrightness"
    _attr_options = ["off", "low", "medium", "high"]


class WebOSSoundSelect(WebOSSelect):
    _attr_name = "Sound Output"
    _key = "soundOutput"

    @property
    def options(self) -> list[str]:
        return self.coordinator.get_sound_options()

    async def async_select_option(self, option: str) -> None:
        await self.coordinator.async_set_sound_output(option)

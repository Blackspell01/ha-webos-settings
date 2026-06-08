from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .coordinator import WebOSSettingsCoordinator


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    coordinator = entry.runtime_data
    async_add_entities([
        WebOSPictureSelect(coordinator, "pictureMode", "Picture Mode"),
        WebOSPictureSelect(coordinator, "peakBrightness", "Peak Brightness"),
        WebOSSoundSelect(coordinator),
    ])


class WebOSPictureSelect(CoordinatorEntity[WebOSSettingsCoordinator], SelectEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator: WebOSSettingsCoordinator, key: str, name: str) -> None:
        super().__init__(coordinator)
        self._key = key
        self._attr_name = name
        self._attr_unique_id = f"{coordinator.tv_entity}_{key}"

    @property
    def device_info(self):
        return self.coordinator.device_info

    @property
    def current_option(self) -> str | None:
        return self.coordinator.data.get(self._key)

    @property
    def options(self) -> list[str]:
        return self.coordinator.get_visible_options(self._key)

    async def async_select_option(self, option: str) -> None:
        await self.coordinator.async_set_picture({self._key: option})


class WebOSSoundSelect(CoordinatorEntity[WebOSSettingsCoordinator], SelectEntity):
    _attr_has_entity_name = True
    _attr_name = "Sound Output"

    def __init__(self, coordinator: WebOSSettingsCoordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.tv_entity}_soundOutput"

    @property
    def device_info(self):
        return self.coordinator.device_info

    @property
    def current_option(self) -> str | None:
        return self.coordinator.data.get("soundOutput")

    @property
    def options(self) -> list[str]:
        return self.coordinator.get_sound_options()

    async def async_select_option(self, option: str) -> None:
        await self.coordinator.async_set_sound_output(option)

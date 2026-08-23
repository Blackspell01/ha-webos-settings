from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .coordinator import WebOSSettingsCoordinator


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    coordinator = entry.runtime_data
    async_add_entities([
        WebOSServiceMenu(coordinator, "instart", "inStart", "InStart Service Menu"),
        WebOSServiceMenu(coordinator, "ezadjust", "ezAdjust", "EzAdjust Service Menu"),
    ])


class WebOSServiceMenu(CoordinatorEntity[WebOSSettingsCoordinator], ButtonEntity):
    _attr_has_entity_name = True
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: WebOSSettingsCoordinator, menu: str, ir_key: str, name: str) -> None:
        super().__init__(coordinator)
        self._ir_key = ir_key
        self._attr_name = name
        self._attr_unique_id = f"{coordinator.tv_entity}_menu_{menu}"

    @property
    def device_info(self):
        return self.coordinator.device_info

    @property
    def available(self) -> bool:
        return self.coordinator.available

    async def async_press(self) -> None:
        await self.coordinator.async_open_service_menu(self._ir_key)

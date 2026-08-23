import asyncio
import logging

from homeassistant.components.webostv import DOMAIN as WEBOSTV_DOMAIN
from homeassistant.core import HomeAssistant, callback, Event
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

_LOGGER = logging.getLogger(__name__)

PICTURE_KEYS = ["backlight", "pictureMode", "peakBrightness", "eyeComfortMode"]

class WebOSSettingsCoordinator(DataUpdateCoordinator[dict]):
    def __init__(self, hass: HomeAssistant, tv_entity: str) -> None:
        super().__init__(hass, _LOGGER, name="WebOS Settings")
        self.tv_entity = tv_entity
        self.data = {}
        self._store = Store(hass, 1, f"webos_settings.{tv_entity}")
        self.picture_modes: list[str] = []
        self._sound_options: list[str] = []
        self._subscribed_client = None
        self._unsubscribe_state = None

    async def async_setup(self) -> None:
        stored = await self._store.async_load()
        if stored:
            self._sound_options = stored.get("sound_options", [])

        @callback
        def _on_state_change(event: Event) -> None:
            new_state = event.data.get("new_state")
            if new_state is None:
                return

            if new_state.state == "on":
                sound = new_state.attributes.get("sound_output")
                if sound and sound != self.data.get("soundOutput"):
                    self.data["soundOutput"] = sound
                    self._add_sound_option(sound)
                    self.async_update_listeners()
                self.hass.async_create_task(self.async_request_refresh())
            elif new_state.state in ("off", "unavailable"):
                self._subscribed_client = None
                self.data = {}
                self.async_update_listeners()

        self._unsubscribe_state = async_track_state_change_event(
            self.hass, [self.tv_entity], _on_state_change
        )

        tv = self.hass.states.get(self.tv_entity)
        if tv and tv.state == "on":
            await self.async_request_refresh()

    def async_teardown(self) -> None:
        if self._unsubscribe_state:
            self._unsubscribe_state()
        self._subscribed_client = None

    def _get_client(self):
        for entry in self.hass.config_entries.async_entries(WEBOSTV_DOMAIN):
            client = getattr(entry, "runtime_data", None)
            if client is not None and client.is_connected():
                return client
        return None

    @property
    def available(self) -> bool:
        return bool(self.data)

    @property
    def device_info(self) -> DeviceInfo | None:
        entry = er.async_get(self.hass).async_get(self.tv_entity)
        if entry is None or entry.device_id is None:
            return None
        return DeviceInfo(
            identifiers={("webos_settings", self.tv_entity)},
            via_device_id=entry.device_id,
            name="LG webOS Settings",
        )

    async def _async_update_data(self) -> dict:
        tv = self.hass.states.get(self.tv_entity)
        if tv is None or tv.state != "on":
            return {}

        client = self._get_client()
        if client is None:
            return self.data

        await self._async_ensure_subscribed(client)

        res = await client.request(
            "settings/getSystemSettingValues",
            {"category": "picture", "key": "pictureMode"},
        )
        self.picture_modes = [
            mode["value"] for mode in res["values"]["arrayExt"] if mode["visible"]
        ]

        return dict(self.data)

    async def _async_ensure_subscribed(self, client) -> None:
        if self._subscribed_client is client:
            return
        self._subscribed_client = client

        async def _on_picture_settings(payload) -> None:
            self.data.update(payload["settings"])
            self.async_update_listeners()
            self.hass.async_create_task(self.async_request_refresh())

        await client.subscribe(
            _on_picture_settings,
            "settings/getSystemSettings",
            {"category": "picture", "keys": PICTURE_KEYS},
        )

    def get_sound_options(self) -> list[str]:
        return list(self._sound_options)

    def _add_sound_option(self, value: str) -> None:
        if value and value not in self._sound_options:
            self._sound_options.append(value)
            self.hass.async_create_task(
                self._store.async_save({"sound_options": self._sound_options})
            )

    async def async_set_picture(self, settings: dict) -> None:
        client = self._get_client()
        await client.request(
            "settings/setSystemSettings", {"category": "picture", "settings": settings}
        )
        self.data.update(settings)
        self.async_update_listeners()

    async def async_set_sound_output(self, output: str) -> None:
        await self.hass.services.async_call(
            "webostv", "select_sound_output",
            {"entity_id": self.tv_entity, "sound_output": output},
            blocking=True,
        )
        self.data["soundOutput"] = output
        self.async_update_listeners()

    async def async_open_service_menu(self, ir_key: str) -> None:
        client = self._get_client()
        await client.request(
            "system.launcher/launch",
            {
                "id": "com.webos.app.factorywin",
                "params": {"id": "executeFactory", "irKey": ir_key},
            },
        )
        await asyncio.sleep(1.5)
        for digit in "0413":
            await client.button(digit)
            await asyncio.sleep(0.2)

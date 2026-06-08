import logging
from homeassistant.core import HomeAssistant, callback, Event
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.helpers.event import async_track_state_change_event, async_call_later
from homeassistant.helpers.storage import Store
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.components.webostv import DOMAIN as WEBOSTV_DOMAIN
from homeassistant.const import EVENT_HOMEASSISTANT_STARTED

_LOGGER = logging.getLogger(__name__)
STORAGE_KEY = "webos_settings"
STORAGE_VERSION = 1

PICTURE_KEYS = ["backlight", "pictureMode", "peakBrightness", "eyeComfortMode"]
SELECT_KEYS = ["pictureMode", "peakBrightness"]
PICTURE_SETTINGS_URI = "settings/getSystemSettings"


class WebOSSettingsCoordinator(DataUpdateCoordinator):
    def __init__(self, hass: HomeAssistant, tv_entity: str) -> None:
        super().__init__(hass, _LOGGER, name="WebOS Settings")
        self.tv_entity = tv_entity
        self.data = {}
        self._store = Store(hass, STORAGE_VERSION, f"{STORAGE_KEY}.{tv_entity}")
        self._visible_options: dict[str, list[str]] = {}
        self._sound_options: list[str] = []
        self._subscribed_uris: set[str] = set()
        self._unsubscribe_state = None

    def _get_client(self):
        for entry in self.hass.config_entries.async_entries(WEBOSTV_DOMAIN):
            client = getattr(entry, "runtime_data", None)
            if client is not None and hasattr(client, "subscribe") and client.is_connected():
                return client
        return None

    @property
    def device_info(self) -> DeviceInfo | None:
        ent_reg = er.async_get(self.hass)
        entry = ent_reg.async_get(self.tv_entity)
        if entry and entry.device_id:
            dev_reg = dr.async_get(self.hass)
            device = dev_reg.async_get(entry.device_id)
            if device:
                return DeviceInfo(identifiers=device.identifiers)
        return None

    async def async_setup(self) -> None:
        stored = await self._store.async_load()
        if stored:
            self._sound_options = stored.get("sound_options", [])

        @callback
        def _on_state_change(event: Event) -> None:
            new_state = event.data.get("new_state")
            old_state = event.data.get("old_state")

            if new_state and new_state.state == "on":
                if not old_state or old_state.state != "on":
                    self.hass.async_create_task(self._async_on_tv_on())
                else:
                    # Already on — check if sound output or content type changed
                    sound = new_state.attributes.get("sound_output")
                    if sound and sound != self.data.get("soundOutput"):
                        self.data["soundOutput"] = sound
                        self._add_sound_option(sound)
                        self.async_update_listeners()
                    self.hass.async_create_task(self._async_refresh_visible_options())
            elif new_state and new_state.state in ("off", "unavailable"):
                self.hass.async_create_task(self._async_unsubscribe())
                self.data = {}
                self.async_update_listeners()

        self._unsubscribe_state = async_track_state_change_event(
            self.hass, [self.tv_entity], _on_state_change
        )

        @callback
        def _initial_setup(_=None):
            self.hass.async_create_task(self._async_on_tv_on())

        if self.hass.is_running:
            async_call_later(self.hass, 5, _initial_setup)
        else:
            self.hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STARTED, _initial_setup)

    async def _async_unsubscribe(self) -> None:
        client = self._get_client()
        for uri in list(self._subscribed_uris):
            if client:
                try:
                    await client.unsubscribe(uri)
                except Exception:
                    pass
        self._subscribed_uris.clear()

    async def _async_on_tv_on(self) -> None:
        await self._async_unsubscribe()
        client = self._get_client()
        if client is None:
            return

        async def _on_picture_settings(payload) -> None:
            settings = (payload or {}).get("settings", {})
            if settings:
                self.data.update(settings)
                self.async_update_listeners()

        try:
            await client.subscribe(
                _on_picture_settings,
                PICTURE_SETTINGS_URI,
                {"category": "picture", "keys": PICTURE_KEYS},
            )
            self._subscribed_uris.add(PICTURE_SETTINGS_URI)
        except Exception as e:
            _LOGGER.warning("Failed to subscribe to picture settings: %s", e)

        tv = self.hass.states.get(self.tv_entity)
        if tv:
            sound = tv.attributes.get("sound_output")
            if sound:
                self.data["soundOutput"] = sound
                self._add_sound_option(sound)

        await self._async_refresh_visible_options(client)

    async def _async_refresh_visible_options(self, client=None) -> None:
        if client is None:
            client = self._get_client()
        if client is None:
            return
        changed = False
        for key in SELECT_KEYS:
            try:
                r = await client.request(
                    "settings/getSystemSettingValues",
                    {"category": "picture", "key": key},
                )
                visible = [
                    e["value"]
                    for e in r.get("values", {}).get("arrayExt", [])
                    if e.get("visible")
                ]
                if visible != self._visible_options.get(key):
                    self._visible_options[key] = visible
                    changed = True
            except Exception as e:
                _LOGGER.debug("getSystemSettingValues %s failed: %s", key, e)
        if changed:
            self.async_update_listeners()

    def _add_sound_option(self, value: str) -> None:
        if value and value not in self._sound_options:
            self._sound_options.append(value)
            self.hass.async_create_task(
                self._store.async_save({"sound_options": self._sound_options})
            )

    def async_teardown(self) -> None:
        if self._unsubscribe_state:
            self._unsubscribe_state()
        self.hass.async_create_task(self._async_unsubscribe())

    def get_visible_options(self, key: str) -> list[str]:
        return list(self._visible_options.get(key, []))

    def get_sound_options(self) -> list[str]:
        return list(self._sound_options)

    async def _async_update_data(self) -> dict:
        return self.data

    async def async_set_picture(self, settings: dict) -> None:
        await self.hass.services.async_call(
            "webostv", "command",
            {
                "entity_id": self.tv_entity,
                "command": "settings/setSystemSettings",
                "payload": {"category": "picture", "settings": settings},
            },
            blocking=True,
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

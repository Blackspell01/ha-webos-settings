import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers import entity_registry as er

DOMAIN = "webos_settings"


class WebOSSettingsConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None) -> ConfigFlowResult:
        ent_reg = er.async_get(self.hass)
        tv_entities = {
            e.entity_id: e.entity_id
            for e in ent_reg.entities.values()
            if e.platform == "webostv" and e.domain == "media_player"
        }

        if not tv_entities:
            return self.async_abort(reason="no_webostv_found")

        if user_input is not None:
            await self.async_set_unique_id(user_input["tv_entity"])
            self._abort_if_unique_id_configured()
            return self.async_create_entry(title=user_input["tv_entity"], data=user_input)

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({
                vol.Required("tv_entity"): vol.In(tv_entities),
            }),
        )

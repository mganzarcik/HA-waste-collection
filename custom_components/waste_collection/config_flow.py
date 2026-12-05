from __future__ import annotations

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback

from .const import CONF_SCHEDULE_PATH, DEFAULT_SCHEDULE_PATH, DOMAIN


class WasteCollectionConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")

        if user_input is not None:
            return self.async_create_entry(
                title="Waste Collection",
                data=user_input,
            )

        schema = vol.Schema(
            {
                vol.Required(
                    CONF_SCHEDULE_PATH,
                    default=DEFAULT_SCHEDULE_PATH,
                ): str,
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return WasteCollectionOptionsFlow(config_entry)


class WasteCollectionOptionsFlow(config_entries.OptionsFlow):
    def __init__(self, config_entry):
        self.config_entry = config_entry

    async def async_step_init(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        current_path = self.config_entry.options.get(
            CONF_SCHEDULE_PATH,
            self.config_entry.data.get(CONF_SCHEDULE_PATH, DEFAULT_SCHEDULE_PATH),
        )
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_SCHEDULE_PATH,
                    default=current_path,
                ): str,
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers.selector import TextSelector, TextSelectorConfig

from .const import CONF_SCHEDULE_JSON, DOMAIN
from .schedule import ScheduleError, get_schedule_json, parse_schedule_text

SCHEMA = vol.Schema(
    {
        vol.Required(CONF_SCHEDULE_JSON): TextSelector(
            TextSelectorConfig(multiline=True)
        ),
    }
)


def _validate(schedule_json: str) -> tuple[dict[str, str], dict[str, str]]:
    """Return ``(errors, description_placeholders)`` for the submitted text."""
    try:
        parse_schedule_text(schedule_json)
    except ScheduleError as err:
        return {CONF_SCHEDULE_JSON: err.key}, {"error": str(err)}
    return {}, {}


class WasteCollectionConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")

        errors: dict[str, str] = {}
        placeholders: dict[str, str] = {}
        suggested: dict[str, Any] = {}
        if user_input is not None:
            schedule_json = user_input[CONF_SCHEDULE_JSON].strip()
            errors, placeholders = _validate(schedule_json)
            if not errors:
                return self.async_create_entry(
                    title="Waste Collection",
                    data={CONF_SCHEDULE_JSON: schedule_json},
                )
            # Keep what the user typed so a typo doesn't mean pasting it again.
            suggested = {CONF_SCHEDULE_JSON: user_input[CONF_SCHEDULE_JSON]}

        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(SCHEMA, suggested),
            errors=errors,
            description_placeholders=placeholders,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return WasteCollectionOptionsFlow(config_entry)


class WasteCollectionOptionsFlow(config_entries.OptionsFlow):
    def __init__(self, config_entry) -> None:
        # Deliberately not ``self.config_entry``: assigning that attribute is
        # deprecated in current Home Assistant (the base class provides it).
        self._entry = config_entry

    async def async_step_init(self, user_input=None):
        errors: dict[str, str] = {}
        placeholders: dict[str, str] = {}
        if user_input is not None:
            schedule_json = user_input[CONF_SCHEDULE_JSON].strip()
            errors, placeholders = _validate(schedule_json)
            if not errors:
                # Saving options triggers the update listener, which reloads
                # the entry so the new schedule takes effect immediately.
                return self.async_create_entry(
                    title="", data={CONF_SCHEDULE_JSON: schedule_json}
                )
            suggested = {CONF_SCHEDULE_JSON: user_input[CONF_SCHEDULE_JSON]}
        else:
            suggested = {CONF_SCHEDULE_JSON: get_schedule_json(self._entry)}

        # Suggested values (not defaults) so an edit isn't reverted on error.
        return self.async_show_form(
            step_id="init",
            data_schema=self.add_suggested_values_to_schema(SCHEMA, suggested),
            errors=errors,
            description_placeholders=placeholders,
        )

"""Schedule parsing and validation.

Shared by the coordinator (``__init__.py``) and the config/options flow so the
schedule text is validated the same way when it is saved and when it is loaded.
"""
from __future__ import annotations

import json
from datetime import date
from typing import Any

from homeassistant.config_entries import ConfigEntry

from .const import CONF_SCHEDULE_JSON

ERR_INVALID_JSON = "invalid_json"
ERR_INVALID_SCHEDULE = "invalid_schedule"


class ScheduleError(ValueError):
    """Raised when a schedule cannot be parsed.

    ``key`` is a translation key (see ``translations/en.json``) so the config
    flow can show a localised error next to the offending field.
    """

    def __init__(self, key: str, message: str) -> None:
        super().__init__(message)
        self.key = key


def get_schedule_json(entry: ConfigEntry) -> str:
    """Return the stored schedule text, or "" if none is stored.

    Options (written by the options flow) override the data from initial setup.
    """
    if CONF_SCHEDULE_JSON in entry.options:
        return entry.options[CONF_SCHEDULE_JSON] or ""
    return entry.data.get(CONF_SCHEDULE_JSON) or ""


def parse_schedule(raw: Any) -> dict[date, list[str]]:
    """Convert the decoded JSON document into ``{date: [labels]}``."""
    if not isinstance(raw, dict) or not isinstance(raw.get("waste_collection"), dict):
        raise ScheduleError(
            ERR_INVALID_SCHEDULE, "JSON must contain a 'waste_collection' object"
        )

    collections: dict[date, list[str]] = {}
    for waste_key, details in raw["waste_collection"].items():
        if not isinstance(details, dict) or not isinstance(
            details.get("dates", []), list
        ):
            raise ScheduleError(
                ERR_INVALID_SCHEDULE, f"Invalid waste type entry: {waste_key}"
            )
        label = details.get("label", waste_key.replace("_", " ").title())
        if not isinstance(label, str) or not label.strip():
            raise ScheduleError(
                ERR_INVALID_SCHEDULE, f"Invalid label for waste type: {waste_key}"
            )
        for date_text in details.get("dates", []):
            if not isinstance(date_text, str):
                raise ScheduleError(
                    ERR_INVALID_SCHEDULE,
                    f"Date for {waste_key} must be a YYYY-MM-DD string",
                )
            try:
                collection_date = date.fromisoformat(date_text)
            except ValueError as err:
                raise ScheduleError(
                    ERR_INVALID_SCHEDULE,
                    f"Invalid date '{date_text}' for {waste_key}; use YYYY-MM-DD",
                ) from err
            collections.setdefault(collection_date, []).append(label)

    return {day: sorted(set(labels)) for day, labels in collections.items()}


def parse_schedule_text(text: str) -> dict[date, list[str]]:
    """Parse a JSON string (file contents or text pasted in the UI)."""
    try:
        raw = json.loads(text)
    except json.JSONDecodeError as err:
        raise ScheduleError(
            ERR_INVALID_JSON, f"{err.msg} (line {err.lineno}, column {err.colno})"
        ) from err
    return parse_schedule(raw)

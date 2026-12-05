from __future__ import annotations

import json
import logging
from datetime import date
from pathlib import Path
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .const import (
    CONF_SCHEDULE_PATH,
    DEFAULT_SCHEDULE_PATH,
    DOMAIN,
    PLATFORMS,
    UPDATE_INTERVAL,
)

_LOGGER = logging.getLogger(__name__)


def _schedule_file(hass: HomeAssistant, configured_path: str) -> Path:
    path = Path(configured_path)
    if path.is_absolute():
        raise HomeAssistantError(
            "Schedule path must be relative to the Home Assistant config directory"
        )
    resolved = (Path(hass.config.config_dir) / path).resolve()
    config_root = Path(hass.config.config_dir).resolve()
    if resolved != config_root and config_root not in resolved.parents:
        raise HomeAssistantError(
            "Schedule path must stay inside the Home Assistant config directory"
        )
    return resolved


def _parse_schedule(raw: dict[str, Any]) -> dict[date, list[str]]:
    if not isinstance(raw, dict) or not isinstance(raw.get("waste_collection"), dict):
        raise ValueError("JSON must contain a 'waste_collection' object")

    collections: dict[date, list[str]] = {}
    for waste_key, details in raw["waste_collection"].items():
        if not isinstance(details, dict) or not isinstance(
            details.get("dates", []), list
        ):
            raise ValueError(f"Invalid waste type entry: {waste_key}")
        label = details.get("label", waste_key.replace("_", " ").title())
        if not isinstance(label, str) or not label.strip():
            raise ValueError(f"Invalid label for waste type: {waste_key}")
        for date_text in details.get("dates", []):
            if not isinstance(date_text, str):
                raise ValueError(f"Date for {waste_key} must be a YYYY-MM-DD string")
            try:
                collection_date = date.fromisoformat(date_text)
            except ValueError as err:
                raise ValueError(
                    f"Invalid date '{date_text}' for {waste_key}; use YYYY-MM-DD"
                ) from err
            collections.setdefault(collection_date, []).append(label)

    return {day: sorted(set(labels)) for day, labels in collections.items()}


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    schedule_path = entry.options.get(
        CONF_SCHEDULE_PATH,
        entry.data.get(CONF_SCHEDULE_PATH, DEFAULT_SCHEDULE_PATH),
    )

    async def async_update_data() -> dict[str, Any]:
        path = _schedule_file(hass, schedule_path)

        def read_schedule() -> dict[date, list[str]]:
            if not path.is_file():
                raise FileNotFoundError(
                    f"Schedule file not found: {path}. Create it using the example in the integration README."
                )
            raw = json.loads(path.read_text(encoding="utf-8"))
            return _parse_schedule(raw)

        try:
            collections = await hass.async_add_executor_job(read_schedule)
        except (OSError, json.JSONDecodeError, ValueError, HomeAssistantError) as err:
            raise UpdateFailed(
                f"Unable to load waste collection schedule: {err}"
            ) from err

        today = dt_util.now().date()
        upcoming = sorted(day for day in collections if day >= today)
        next_date = upcoming[0] if upcoming else None
        next_bins = collections.get(next_date, []) if next_date else []
        today_bins = collections.get(today, [])
        tomorrow = today.fromordinal(today.toordinal() + 1)
        tomorrow_bins = collections.get(tomorrow, [])

        return {
            "next_date": next_date,
            "next_bins": next_bins,
            "today_bins": today_bins,
            "tomorrow_bins": tomorrow_bins,
            "all_collections": {
                day.isoformat(): bins
                for day, bins in sorted(collections.items())
                if day >= today
            },
            "schedule_path": schedule_path,
        }

    coordinator = DataUpdateCoordinator(
        hass,
        _LOGGER,
        name=DOMAIN,
        update_interval=UPDATE_INTERVAL,
        update_method=async_update_data,
    )
    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    async def async_reload_schedule(call: ServiceCall) -> None:
        for config_entry in hass.config_entries.async_entries(DOMAIN):
            await config_entry.runtime_data.async_refresh()

    if not hass.services.has_service(DOMAIN, "reload"):
        hass.services.async_register(
            DOMAIN,
            "reload",
            async_reload_schedule,
            schema=vol.Schema({}),
        )

    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    return True


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    return unload_ok

from __future__ import annotations

import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from .const import DOMAIN, PLATFORMS, UPDATE_INTERVAL
from .schedule import ScheduleError, get_schedule_json, parse_schedule_text

_LOGGER = logging.getLogger(__name__)


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    schedule_json = get_schedule_json(entry)
    if not schedule_json:
        # Entries created by older, file-based versions have no stored schedule.
        raise ConfigEntryError(
            "No schedule is configured. Open the integration's Configure dialog "
            "and paste your schedule JSON, or remove and re-add the integration."
        )
    try:
        # The schedule only changes when the options are saved (which reloads
        # this entry), so it is parsed once here rather than on every refresh.
        collections = parse_schedule_text(schedule_json)
    except ScheduleError as err:
        raise ConfigEntryError(f"The stored schedule is invalid: {err}") from err

    async def async_update_data() -> dict[str, Any]:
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
        }

    coordinator = DataUpdateCoordinator(
        hass,
        _LOGGER,
        config_entry=entry,
        name=DOMAIN,
        update_interval=UPDATE_INTERVAL,
        update_method=async_update_data,
    )
    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    return True


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    return unload_ok

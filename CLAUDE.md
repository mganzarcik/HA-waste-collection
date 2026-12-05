# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Quick start

1. **Install the integration** in Home Assistant (HACS custom repository).
   ```bash
   # In your Home Assistant config directory:
   cp -r /mnt/c/dev/hacs waste collection/custom_components/waste_collection .
   # Add the repo to HACS as a Custom repository, category: Integration.
   ```
2. **Restart Home Assistant**, then add the integration (**Settings → Devices & services**).
3. **Provide a schedule** by pasting the JSON (format below, example in `examples/schedule.json`) into the setup form. Editing it later in the options form reloads the entry automatically.

## Development commands

| Purpose | Command | Notes |
|---------|---------|-------|
| Install dependencies (none for this repo) | `pip install -r requirements.txt` (optional) | The integration has no external Python requirements. |
| Lint with flake8 | `flake8 custom_components/waste_collection` | Install flake8 first: `pip install flake8`. |
| Format check with black | `black --check custom_components/waste_collection` | Install black: `pip install black`. |
| Static type checking with mypy | `mypy --strict custom_components/waste_collection` | Install mypy: `pip install mypy`. |
| Run tests (none) | *none* | Add `pytest` tests in `tests/` if desired. |

> **Tip:** You can bundle these into a `pre-commit` configuration for automatic checking.

## Architecture overview

The integration uses Home Assistant’s **DataUpdateCoordinator**, refreshed every 15 minutes (`UPDATE_INTERVAL`) so the today/tomorrow/next values roll over. The schedule itself is the JSON text stored in the config entry (`schedule_json`); it is parsed once in `async_setup_entry` by `schedule.parse_schedule_text`, which builds a dictionary mapping dates to lists of waste types. All sensors are **coordinator entities** that read the latest data:

| Sensor | Description | Entity ID |
|--------|-------------|-----------|
| `sensor.waste_collection_next_collection` | Next collection date (including today if due). | `sensor.waste_collection_next_collection` |
| `sensor.waste_collection_next_bins` | Comma‑separated list of waste types on the next collection date. | `sensor.waste_collection_next_bins` |
| `sensor.waste_collection_today` | Waste types due today. | `sensor.waste_collection_today` |
| `sensor.waste_collection_tomorrow` | Waste types due tomorrow. | `sensor.waste_collection_tomorrow` |
| `binary_sensor.waste_collection_collection_today` | On if any collection is due today. | `binary_sensor.waste_collection_collection_today` |

All sensors share the same `DeviceInfo` so they appear as one device in Home Assistant.

### Schedule format

The JSON schema is:

```json
{
  "year": 2026,
  "waste_collection": {
    "plastic": { "label": "Plastic", "color": "yellow", "dates": ["2026-01-07", …] },
    "paper":   { "label": "Paper",   "color": "blue",   "dates": ["2026-01-21", …] },
    "glass":   { "label": "Glass",   "color": "green",  "dates": ["2026-01-28", …] }
  }
}
```
- The `year` field is descriptive only; dates are parsed via `datetime.date.fromisoformat`.
- Invalid JSON or dates raise `ScheduleError` (a `ValueError`) carrying a translation key. The config/options flow shows it as a form error. If a stored schedule is missing or invalid at setup (e.g. an entry created by an older, file-based version), `async_setup_entry` raises `ConfigEntryError` with an actionable message.

### Config flow

A single required multiline field, `schedule_json`. The text is validated before saving and stored in `config_entry.data` on setup and in `config_entry.options` after the options flow; `schedule.get_schedule_json()` prefers options over data. Saving options reloads the entry via the update listener, so edits apply immediately. There is no file-based schedule and no `waste_collection.reload` service.

### Blueprint

A built‑in automation blueprint (`blueprints/automation/waste_collection/morning_notification.yaml`) sends a mobile notification at a configurable time if the binary sensor is `on`. It demonstrates how to use the sensor attributes (`bins`).

## File structure highlights

```
custom_components/waste_collection/
├── __init__.py          # Sets up the coordinator and platforms
├── sensor.py            # Sensor entities
├── binary_sensor.py     # Binary sensor entity
├── config_flow.py       # Config and options flows (JSON textarea)
├── schedule.py          # Schedule parsing/validation shared by coordinator and flows
├── const.py             # Constants
├── manifest.json        # Integration metadata
└── translations/en.json

```

## Common pitfalls

- The schedule JSON must be valid; otherwise the form shows an error and nothing is saved.
- Don't use `default=` on the form field: it would be reapplied after an error or edit. Use suggested values (`add_suggested_values_to_schema`).
- Don't assign `self.config_entry` in the options flow; it is deprecated.
- `homeassistant` must be at least version `2024.11.0` (see `hacs.json`): the coordinator is created with `config_entry=entry`, and the entities read `coordinator.config_entry`, both of which need 2024.11. Omitting `config_entry` relies on a ContextVar lookup that Home Assistant is removing (2026.8).

## Extending the integration

To add a new waste type:

1. Add a new entry under `"waste_collection"` in the schedule JSON.
2. Optionally add a `color` for UI theming (currently unused).
3. No code changes required; the coordinator will pick it up automatically.



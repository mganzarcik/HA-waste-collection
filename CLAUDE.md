# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Quick start

1. **Install the integration** in Home Assistant (HACS custom repository).
   ```bash
   # In your Home Assistant config directory:
   cp -r /mnt/c/dev/hacs waste collection/custom_components/waste_collection .
   # Add the repo to HACS as a Custom repository, category: Integration.
   ```
2. **Create a schedule JSON file** as described in the README, e.g. `/config/waste_collection/schedule.json`.
3. **Restart Home Assistant** or call the service `waste_collection.reload` to load the new schedule.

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

The integration uses Home Assistant’s **DataUpdateCoordinator** to poll a JSON schedule file every 15 minutes (`UPDATE_INTERVAL`). The coordinator parses the file and builds a dictionary mapping dates to lists of waste types (`_parse_schedule`). All sensors are **coordinator entities** that read the latest data:

| Sensor | Description | Entity ID |
|--------|-------------|-----------|
| `sensor.waste_collection_next_collection` | Next collection date (including today if due). | `sensor.waste_collection_next_collection` |
| `sensor.waste_collection_next_bins` | Comma‑separated list of waste types on the next collection date. | `sensor.waste_collection_next_bins` |
| `sensor.waste_collection_today` | Waste types due today. | `sensor.waste_collection_today` |
| `sensor.waste_collection_tomorrow` | Waste types due tomorrow. | `sensor.waste_collection_tomorrow` |
| `binary_sensor.waste_collection_collection_today` | On if any collection is due today. | `binary_sensor.waste_collection_collection_today` |

All sensors share the same `DeviceInfo` so they appear as one device in Home Assistant.

### Schedule file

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
- Invalid JSON or dates cause an `UpdateFailed` exception, which Home Assistant reports in the logs.

### Config flow

A simple UI lets the user choose the schedule path (relative to `/config`). The path is stored in `config_entry.options["schedule_path"]` and can be updated via the options flow.

### Service API

`waste_collection.reload` triggers a refresh of the schedule file, useful after editing the JSON.

### Blueprint

A built‑in automation blueprint (`blueprints/automation/waste_collection/morning_notification.yaml`) sends a mobile notification at a configurable time if the binary sensor is `on`. It demonstrates how to use the sensor attributes (`bins`).

## File structure highlights

```
custom_components/waste_collection/
├── __init__.py          # Sets up the coordinator, services, and config flow
├── sensor.py            # Sensor entities
├── binary_sensor.py     # Binary sensor entity
├── config_flow.py       # Config and options flows
├── services.yaml        # Service definitions
├── const.py             # Constants
├── manifest.json        # Integration metadata
├── strings.json / translations/en.json
└── example schedule.json
```

## Common pitfalls

- The schedule path must be relative to the Home Assistant config directory; absolute paths are rejected.
- The JSON file must exist and be valid; otherwise Home Assistant logs an error.
- `homeassistant` must be at least version `2024.6.0` (see `hacs.json`).

## Extending the integration

To add a new waste type:

1. Add a new entry under `"waste_collection"` in the schedule JSON.
2. Optionally add a `color` for UI theming (currently unused).
3. No code changes required; the coordinator will pick it up automatically.



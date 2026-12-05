from datetime import timedelta

DOMAIN = "waste_collection"
PLATFORMS = ["sensor", "binary_sensor"]
CONF_SCHEDULE_PATH = "schedule_path"
DEFAULT_SCHEDULE_PATH = "waste_collection/schedule.json"
UPDATE_INTERVAL = timedelta(minutes=15)

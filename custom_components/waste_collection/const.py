from datetime import timedelta

DOMAIN = "waste_collection"
PLATFORMS = ["sensor", "binary_sensor"]
CONF_SCHEDULE_JSON = "schedule_json"
UPDATE_INTERVAL = timedelta(minutes=15)

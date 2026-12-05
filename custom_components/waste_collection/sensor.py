from __future__ import annotations

from homeassistant.components.sensor import SensorEntity, SensorDeviceClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities
):
    coordinator = entry.runtime_data
    async_add_entities(
        [
            WasteCollectionNextSensor(coordinator, entry),
            WasteCollectionNextBinsSensor(coordinator, entry),
            WasteCollectionTodaySensor(coordinator, entry),
            WasteCollectionTomorrowSensor(coordinator, entry),
        ]
    )


class WasteCollectionEntity(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator, entry):
        super().__init__(coordinator)
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="Waste Collection",
            manufacturer="Community",
            model="Collection calendar",
        )


class WasteCollectionNextSensor(WasteCollectionEntity):
    _attr_translation_key = "next_collection"
    _attr_icon = "mdi:calendar-arrow-right"
    _attr_device_class = SensorDeviceClass.DATE

    @property
    def unique_id(self):
        return f"{self.coordinator.config_entry.entry_id}_next_collection"

    @property
    def native_value(self):
        next_date = self.coordinator.data["next_date"]
        return next_date


class WasteCollectionNextBinsSensor(WasteCollectionEntity):
    _attr_translation_key = "next_bins"
    _attr_icon = "mdi:trash-can-outline"

    @property
    def unique_id(self):
        return f"{self.coordinator.config_entry.entry_id}_next_bins"

    @property
    def native_value(self):
        bins = self.coordinator.data["next_bins"]
        return ", ".join(bins) if bins else "Nothing upcoming"

    @property
    def extra_state_attributes(self):
        return {
            "collection_date": (
                self.coordinator.data["next_date"].isoformat()
                if self.coordinator.data["next_date"]
                else None
            ),
            "bins": self.coordinator.data["next_bins"],
            "all_upcoming_collections": self.coordinator.data["all_collections"],
        }


class WasteCollectionTodaySensor(WasteCollectionEntity):
    _attr_translation_key = "today"
    _attr_icon = "mdi:delete-clock"

    @property
    def unique_id(self):
        return f"{self.coordinator.config_entry.entry_id}_today"

    @property
    def native_value(self):
        bins = self.coordinator.data["today_bins"]
        return ", ".join(bins) if bins else "Nothing today"

    @property
    def extra_state_attributes(self):
        return {"bins": self.coordinator.data["today_bins"]}


class WasteCollectionTomorrowSensor(WasteCollectionEntity):
    _attr_translation_key = "tomorrow"
    _attr_icon = "mdi:calendar-today"

    @property
    def unique_id(self):
        return f"{self.coordinator.config_entry.entry_id}_tomorrow"

    @property
    def native_value(self):
        bins = self.coordinator.data["tomorrow_bins"]
        return ", ".join(bins) if bins else "Nothing tomorrow"

    @property
    def extra_state_attributes(self):
        return {"bins": self.coordinator.data["tomorrow_bins"]}

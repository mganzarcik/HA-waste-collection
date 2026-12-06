from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities
):
    async_add_entities([WasteCollectionTodayBinarySensor(entry.runtime_data, entry), 
        WasteCollectionTomorrowBinarySensor(entry.runtime_data, entry)])


class WasteCollectionTodayBinarySensor(CoordinatorEntity, BinarySensorEntity):
    _attr_has_entity_name = True
    _attr_translation_key = "collection_today"
    _attr_icon = "mdi:trash-can"

    def __init__(self, coordinator, entry):
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_collection_today"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="Waste Collection",
            manufacturer="Community",
            model="Collection calendar",
        )

    @property
    def is_on(self):
        return bool(self.coordinator.data["today_bins"])

    @property
    def extra_state_attributes(self):
        return {"bins": self.coordinator.data["today_bins"]}

class WasteCollectionTomorrowBinarySensor(CoordinatorEntity, BinarySensorEntity):
    _attr_has_entity_name = True
    _attr_translation_key = "collection_tomorrow"
    _attr_icon = "mdi:trash-can"

    def __init__(self, coordinator, entry):
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_collection_tomorrow"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="Waste Collection",
            manufacturer="Community",
            model="Collection calendar",
        )

    @property
    def is_on(self):
        return bool(self.coordinator.data["tomorrow_bins"])

    @property
    def extra_state_attributes(self):
        return {"bins": self.coordinator.data["tomorrow_bins"]}

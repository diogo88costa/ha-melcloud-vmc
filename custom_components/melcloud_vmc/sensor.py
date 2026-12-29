"""Temperaturas medidas pela VMC."""
from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import UnitOfTemperature

from . import VmcEntity

SENSORS = {
    "room_temperature": "Temperatura interior",
    "outside_temperature": "Temperatura exterior",
}


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    """Criar entidades."""
    async_add_entities(
        VmcTemperature(c, key) for c in entry.runtime_data for key in SENSORS
    )


class VmcTemperature(VmcEntity, SensorEntity):
    """Temperatura."""

    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS

    def __init__(self, coordinator, key: str) -> None:
        super().__init__(coordinator, key)
        self._key = key
        self._attr_name = SENSORS[key]

    @property
    def native_value(self) -> float | None:
        return getattr(self.device, self._key)

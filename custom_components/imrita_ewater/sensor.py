"""Flow rate sensor for an IMRITA softener."""

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import UnitOfVolumeFlowRate
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import ImritaConfigEntry, ImritaCoordinator
from .entity import ImritaEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: ImritaConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Add the flow sensor."""
    async_add_entities([FlowRateSensor(entry.runtime_data)])


class FlowRateSensor(ImritaEntity, SensorEntity):
    """Current water flow through the softener."""

    _attr_device_class = SensorDeviceClass.VOLUME_FLOW_RATE
    _attr_native_unit_of_measurement = UnitOfVolumeFlowRate.LITERS_PER_MINUTE
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: ImritaCoordinator) -> None:
        super().__init__(coordinator, "flow_rate")

    @property
    def native_value(self) -> float | None:
        """Return the most recent flow reading."""
        return self.coordinator.data.flow_rate

    @property
    def available(self) -> bool:
        """Return availability for the latest flow reading."""
        return super().available and self.native_value is not None

"""Salt and regeneration status for an IMRITA softener."""

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import ImritaConfigEntry, ImritaCoordinator
from .entity import ImritaEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: ImritaConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Add the salt and regeneration sensors."""
    coordinator = entry.runtime_data
    async_add_entities([LowSaltSensor(coordinator), RegenerationSensor(coordinator)])


class ImritaBinarySensor(ImritaEntity, BinarySensorEntity):
    """A read-only binary value that can be absent in a status response."""

    @property
    def available(self) -> bool:
        """Return availability for the latest reading."""
        return super().available and self.is_on is not None


class LowSaltSensor(ImritaBinarySensor):
    """The softener's low-salt alarm."""

    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(self, coordinator: ImritaCoordinator) -> None:
        super().__init__(coordinator, "low_salt")

    @property
    def is_on(self) -> bool | None:
        """Return whether the alarm is active."""
        return self.coordinator.data.low_salt


class RegenerationSensor(ImritaBinarySensor):
    """Whether regeneration is in progress."""

    _attr_device_class = BinarySensorDeviceClass.RUNNING

    def __init__(self, coordinator: ImritaCoordinator) -> None:
        super().__init__(coordinator, "regenerating")

    @property
    def is_on(self) -> bool | None:
        """Return whether the unit is regenerating."""
        return self.coordinator.data.regenerating

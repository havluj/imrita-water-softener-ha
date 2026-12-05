"""Read-only status indicators for an IMRITA softener."""

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import ImritaConfigEntry, ImritaCoordinator
from .client import Status
from .entity import ImritaEntity


@dataclass(frozen=True, kw_only=True)
class ImritaBinarySensorDescription(BinarySensorEntityDescription):
    """Describe how to read an indicator from the current status."""

    value_fn: Callable[[Status], bool | None]


SENSORS = (
    ImritaBinarySensorDescription(
        key="valve_open",
        device_class=BinarySensorDeviceClass.OPENING,
        value_fn=lambda status: status.valve_open,
    ),
    ImritaBinarySensorDescription(
        key="producing_water",
        device_class=BinarySensorDeviceClass.RUNNING,
        value_fn=lambda status: status.producing_water,
    ),
    ImritaBinarySensorDescription(
        key="regenerating",
        device_class=BinarySensorDeviceClass.RUNNING,
        value_fn=lambda status: status.regenerating,
    ),
    ImritaBinarySensorDescription(
        key="leak",
        device_class=BinarySensorDeviceClass.MOISTURE,
        value_fn=lambda status: status.leak,
    ),
    ImritaBinarySensorDescription(
        key="low_salt",
        device_class=BinarySensorDeviceClass.PROBLEM,
        value_fn=lambda status: status.low_salt,
    ),
    ImritaBinarySensorDescription(
        key="low_power",
        device_class=BinarySensorDeviceClass.PROBLEM,
        value_fn=lambda status: status.low_power,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: ImritaConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Add the binary status sensors."""
    async_add_entities(
        ImritaBinarySensor(entry.runtime_data, description) for description in SENSORS
    )


class ImritaBinarySensor(ImritaEntity, BinarySensorEntity):
    """A read-only binary value that can be absent in a status response."""

    entity_description: ImritaBinarySensorDescription

    def __init__(
        self, coordinator: ImritaCoordinator, description: ImritaBinarySensorDescription
    ) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def available(self) -> bool:
        """Return availability for the latest reading."""
        return super().available and self.is_on is not None

    @property
    def is_on(self) -> bool | None:
        """Return the indicator from the latest status."""
        return self.entity_description.value_fn(self.coordinator.data)

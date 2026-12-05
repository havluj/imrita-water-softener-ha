"""Flow rate and settings sensors for an IMRITA softener."""

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import UnitOfTime, UnitOfVolume, UnitOfVolumeFlowRate
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import ImritaConfigEntry, ImritaCoordinator
from .cloud import EwaterCoordinator
from .entity import ImritaEntity, device_info

SETTINGS = (
    SensorEntityDescription(key="model"),
    SensorEntityDescription(
        key="salt_mode",
        device_class=SensorDeviceClass.ENUM,
        options=["wet_salt", "dry_salt"],
    ),
    SensorEntityDescription(
        key="resin_volume",
        device_class=SensorDeviceClass.VOLUME,
        native_unit_of_measurement=UnitOfVolume.LITERS,
    ),
    SensorEntityDescription(key="water_hardness", native_unit_of_measurement="mg/L"),
    SensorEntityDescription(key="regeneration_time"),
    SensorEntityDescription(
        key="regeneration_interval", native_unit_of_measurement=UnitOfTime.DAYS
    ),
    SensorEntityDescription(
        key="refill_duration", native_unit_of_measurement=UnitOfTime.MINUTES
    ),
    SensorEntityDescription(
        key="downstream_regeneration_duration",
        native_unit_of_measurement=UnitOfTime.MINUTES,
    ),
    SensorEntityDescription(
        key="upstream_regeneration_duration",
        native_unit_of_measurement=UnitOfTime.MINUTES,
    ),
    SensorEntityDescription(
        key="rinse_duration", native_unit_of_measurement=UnitOfTime.MINUTES
    ),
    SensorEntityDescription(
        key="backwash_duration", native_unit_of_measurement=UnitOfTime.MINUTES
    ),
    SensorEntityDescription(
        key="single_use_volume_limit",
        device_class=SensorDeviceClass.VOLUME,
        native_unit_of_measurement=UnitOfVolume.LITERS,
    ),
    SensorEntityDescription(
        key="single_use_duration_limit", native_unit_of_measurement=UnitOfTime.MINUTES
    ),
    SensorEntityDescription(
        key="automatic_water_restore_delay", native_unit_of_measurement=UnitOfTime.SECONDS
    ),
    SensorEntityDescription(
        key="automatic_valve_closing_interval", native_unit_of_measurement=UnitOfTime.DAYS
    ),
    SensorEntityDescription(
        key="unit_preference",
        device_class=SensorDeviceClass.ENUM,
        options=["metric", "us_customary"],
    ),
    SensorEntityDescription(key="device_clock"),
    SensorEntityDescription(key="device_time_zone"),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: ImritaConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Add flow and configuration sensors from the shared coordinator."""
    coordinator = entry.runtime_data
    entities: list[SensorEntity] = (
        [FlowRateSensor(coordinator)]
        + [SettingSensor(coordinator, description) for description in SETTINGS]
    )
    if coordinator.cloud is not None:
        entities.extend(
            UsageSensor(coordinator.cloud, period)
            for period in ("latest_day", "week", "month", "year")
        )
    async_add_entities(entities)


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


class SettingSensor(ImritaEntity, SensorEntity):
    """A read-only setting reported by the softener."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(
        self, coordinator: ImritaCoordinator, description: SensorEntityDescription
    ) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> int | str | None:
        """Return the setting from the latest status response."""
        return getattr(self.coordinator.data.settings, self.entity_description.key)

    @property
    def available(self) -> bool:
        """Return availability for this setting."""
        return super().available and self.native_value is not None


class UsageSensor(CoordinatorEntity[EwaterCoordinator], SensorEntity):
    """A dated usage reading or an app report total."""

    _attr_has_entity_name = True
    _attr_device_class = SensorDeviceClass.VOLUME
    _attr_native_unit_of_measurement = UnitOfVolume.LITERS

    def __init__(self, coordinator: EwaterCoordinator, period: str) -> None:
        super().__init__(coordinator)
        self._period = period
        self._attr_translation_key = f"water_usage_{period}"
        self._attr_unique_id = f"{coordinator.mac}_{self._attr_translation_key}"
        self._attr_device_info = device_info(coordinator.mac)

    @property
    def native_value(self) -> int | float | None:
        """Return the report reading in liters."""
        report = self.coordinator.data
        return getattr(report, self._period) if report is not None else None

    @property
    def available(self) -> bool:
        """Show a reading only for a successful refresh with data."""
        return super().available and self.native_value is not None

    @property
    def extra_state_attributes(self) -> dict | None:
        """Expose the dated source records for dashboard charts and templates."""
        if not self.available:
            return None
        report = self.coordinator.data
        if self._period == "latest_day":
            return {
                "report_date": report.daily[-1][0],
                "daily_usage_liters": dict(report.daily),
            }
        if self._period == "year":
            return {"yearly_usage_liters": dict(report.yearly)}
        return None

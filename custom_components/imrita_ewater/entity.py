"""Shared coordinator entity setup."""

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import ImritaCoordinator
from .const import DOMAIN, MODEL


def device_info(mac: str) -> DeviceInfo:
    """Describe the softener shared by the LAN and account entities."""
    return DeviceInfo(
        identifiers={(DOMAIN, mac)},
        manufacturer="IMRITA",
        model=MODEL,
        name=f"IMRITA {MODEL}",
    )


class ImritaEntity(CoordinatorEntity[ImritaCoordinator]):
    """Base entity identified by the softener's MAC and telemetry key."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: ImritaCoordinator, key: str) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.mac}_{key}"
        self._attr_translation_key = key
        self._attr_device_info = device_info(coordinator.mac)

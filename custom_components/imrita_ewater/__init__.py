"""IMRITA E-water integration."""

from datetime import timedelta
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .client import ConnectionError, ImritaClient, ProtocolError, Status
from .const import DOMAIN, NAME

_LOGGER = logging.getLogger(__name__)
PLATFORMS = (Platform.SENSOR, Platform.BINARY_SENSOR)


class ImritaCoordinator(DataUpdateCoordinator[Status]):
    """Refresh telemetry for one softener."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=NAME,
            update_interval=timedelta(seconds=10),
            always_update=False,
        )
        self.client = async_get_client(hass)
        self.host = entry.data[CONF_HOST]
        assert entry.unique_id is not None
        self.mac = entry.unique_id

    async def _async_update_data(self) -> Status:
        try:
            return await self.client.read_status(self.host, self.mac)
        except (ConnectionError, ProtocolError) as err:
            raise UpdateFailed(str(err)) from err


type ImritaConfigEntry = ConfigEntry[ImritaCoordinator]


@callback
def async_get_client(hass: HomeAssistant) -> ImritaClient:
    """Share the fixed local UDP reply port across config flows and entries."""
    if DOMAIN not in hass.data:
        hass.data[DOMAIN] = ImritaClient()
    return hass.data[DOMAIN]


async def async_setup_entry(hass: HomeAssistant, entry: ImritaConfigEntry) -> bool:
    """Set up an IMRITA softener."""
    coordinator = ImritaCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ImritaConfigEntry) -> bool:
    """Unload the telemetry platforms."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

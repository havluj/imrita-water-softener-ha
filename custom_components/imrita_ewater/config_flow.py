"""Set up an IMT-S4 by its local IPv4 address."""

from ipaddress import IPv4Address

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_HOST

from . import async_get_client
from .client import ConnectionError, PortInUseError, ProtocolError, UnsupportedDeviceError
from .const import DOMAIN, MODEL, NAME


class ImritaConfigFlow(ConfigFlow, domain=DOMAIN):
    """Discover and verify the softener before storing its address."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, str] | None = None
    ) -> ConfigFlowResult:
        """Add a softener."""
        return await self._async_setup_host("user", user_input)

    async def async_step_reconfigure(
        self, user_input: dict[str, str] | None = None
    ) -> ConfigFlowResult:
        """Update the local address of an existing softener."""
        return await self._async_setup_host("reconfigure", user_input)

    async def _async_setup_host(
        self, step_id: str, user_input: dict[str, str] | None
    ) -> ConfigFlowResult:
        reconfigure = step_id == "reconfigure"
        entry = self._get_reconfigure_entry() if reconfigure else None
        host = entry.data[CONF_HOST] if entry else ""
        errors = {}
        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            try:
                address = IPv4Address(host)
                if (
                    address.is_unspecified
                    or address.is_multicast
                    or host == "255.255.255.255"
                ):
                    raise ValueError
            except ValueError:
                errors[CONF_HOST] = "invalid_host"
            else:
                client = async_get_client(self.hass)
                try:
                    mac = await client.discover(host)
                    await client.read_status(host, mac)
                except PortInUseError:
                    errors["base"] = "port_in_use"
                except (ConnectionError, ProtocolError):
                    errors["base"] = "cannot_connect"
                except UnsupportedDeviceError:
                    errors["base"] = "unsupported_device"
                else:
                    await self.async_set_unique_id(mac)
                    if entry:
                        self._abort_if_unique_id_mismatch()
                        return self.async_update_reload_and_abort(
                            entry, data_updates={CONF_HOST: host}
                        )
                    self._abort_if_unique_id_configured()
                    return self.async_create_entry(
                        title=f"{NAME} {MODEL}", data={CONF_HOST: host}
                    )

        return self.async_show_form(
            step_id=step_id,
            data_schema=self.add_suggested_values_to_schema(
                vol.Schema({vol.Required(CONF_HOST): str}), {CONF_HOST: host}
            ),
            errors=errors,
        )

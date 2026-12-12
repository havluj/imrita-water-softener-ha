"""Set up an IMT-S4 by its local IPv4 address."""

from ipaddress import IPv4Address

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from . import async_get_client
from .client import ConnectionError, PortInUseError, ProtocolError, UnsupportedDeviceError
from .cloud import CloudAuthError, CloudDeviceError, CloudError, EwaterClient
from .const import CONF_EWATER_ACCOUNT, DOMAIN, MODEL, NAME


class ImritaConfigFlow(ConfigFlow, domain=DOMAIN):
    """Discover and verify the softener before storing its address."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> "ImritaOptionsFlow":
        """Configure optional E-water usage reports."""
        return ImritaOptionsFlow()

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


class ImritaOptionsFlow(OptionsFlowWithReload):
    """Link, replace, or unlink the vendor account for this device."""

    async def async_step_init(
        self, user_input: dict | None = None
    ) -> ConfigFlowResult:
        """Show account actions."""
        if CONF_EWATER_ACCOUNT not in self.config_entry.options:
            return await self.async_step_connect_account()
        return self.async_show_menu(
            step_id="init", menu_options=["connect_account", "disconnect_account"]
        )

    async def async_step_connect_account(
        self, user_input: dict[str, str] | None = None
    ) -> ConfigFlowResult:
        """Validate credentials and account access to this softener."""
        errors: dict[str, str] = {}
        if user_input is not None:
            username = user_input[CONF_USERNAME].strip()
            password = user_input[CONF_PASSWORD]
            mac = self.config_entry.unique_id
            if mac is None:
                errors["base"] = "missing_device_identity"
            elif not username or not password:
                errors["base"] = "invalid_auth"
            else:
                client = EwaterClient(
                    async_get_clientsession(self.hass), mac, username, password
                )
                try:
                    await client.read_report(self.hass.config.time_zone)
                except CloudAuthError:
                    errors["base"] = "invalid_auth"
                except CloudDeviceError:
                    errors["base"] = "device_not_found"
                except CloudError:
                    errors["base"] = "cannot_connect_cloud"
                else:
                    account = {CONF_USERNAME: username, CONF_PASSWORD: password}
                    return self.async_create_entry(
                        data={**self.config_entry.options, CONF_EWATER_ACCOUNT: account}
                    )

        return self.async_show_form(
            step_id="connect_account",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_USERNAME): TextSelector(
                        TextSelectorConfig(type=TextSelectorType.EMAIL)
                    ),
                    vol.Required(CONF_PASSWORD): TextSelector(
                        TextSelectorConfig(type=TextSelectorType.PASSWORD)
                    ),
                }
            ),
            errors=errors,
        )

    async def async_step_disconnect_account(
        self, user_input: dict | None = None
    ) -> ConfigFlowResult:
        """Remove the login and stop fetching cloud reports."""
        if user_input is not None:
            options = dict(self.config_entry.options)
            options.pop(CONF_EWATER_ACCOUNT, None)
            return self.async_create_entry(data=options)
        return self.async_show_form(step_id="disconnect_account")

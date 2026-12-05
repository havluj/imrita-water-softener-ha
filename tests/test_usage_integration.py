"""Exercise optional reports through Home Assistant's config flow and lifecycle."""

import asyncio
from contextlib import asynccontextmanager
import logging
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from homeassistant import bootstrap, loader
from homeassistant.config_entries import SOURCE_USER
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry

from custom_components.imrita_ewater.client import ConnectionError, ImritaClient, Status
from custom_components.imrita_ewater.cloud import (
    CloudAuthError,
    CloudError,
    EwaterClient,
    UsageReport,
)
from custom_components.imrita_ewater.const import CONF_EWATER_ACCOUNT, DOMAIN

MAC = "021122334455"
LOGIN = {"username": "test@example.com", "password": "test-password"}
REPORT = UsageReport((("2026-01-03", 17.5),), (("2026", 42.8),))


@asynccontextmanager
async def running_ha(folder):
    hass = HomeAssistant(str(folder))
    loader.async_setup(hass)
    hass.config.skip_pip = True
    assert await bootstrap.async_from_config_dict({}, hass) is hass
    await hass.async_start()
    try:
        yield hass
    finally:
        await hass.async_stop(force=True)


async def wait_for_state(hass, entity_id, expected):
    async with asyncio.timeout(5):
        while (state := hass.states.get(entity_id)) is None or state.state != expected:
            await asyncio.sleep(0.01)
    return state


def entities(hass, entry):
    return {
        item.unique_id.split("_", 1)[1]: item.entity_id
        for item in entity_registry.async_entries_for_config_entry(
            entity_registry.async_get(hass), entry.entry_id
        )
    }


class UsageIntegrationTests(unittest.IsolatedAsyncioTestCase):
    async def test_opt_in_outage_restart_and_disconnect(self):
        with (
            TemporaryDirectory() as config_dir,
            patch.object(ImritaClient, "discover", return_value=MAC),
            patch.object(
                ImritaClient, "read_status", return_value=Status(flow_rate=0.5)
            ) as local_read,
            patch("custom_components.imrita_ewater.cloud.async_get_clientsession"),
            patch("custom_components.imrita_ewater.config_flow.async_get_clientsession"),
            patch.object(EwaterClient, "read_report", return_value=REPORT) as cloud_read,
        ):
            folder = Path(config_dir)
            (folder / "configuration.yaml").write_text("{}\n")
            (folder / "custom_components").symlink_to(
                Path(__file__).resolve().parents[1] / "custom_components",
                target_is_directory=True,
            )
            async with running_ha(folder) as hass:
                form = await hass.config_entries.flow.async_init(
                    DOMAIN, context={"source": SOURCE_USER}
                )
                result = await hass.config_entries.flow.async_configure(
                    form["flow_id"], {"host": "192.0.2.1"}
                )
                self.assertIs(result["type"], FlowResultType.CREATE_ENTRY)
                await hass.async_block_till_done()
                entry, = hass.config_entries.async_entries(DOMAIN)
                baseline = entities(hass, entry)
                self.assertEqual(len(baseline), 25)
                self.assertEqual(hass.states.get(baseline["flow_rate"]).state, "0.5")
                cloud_read.assert_not_awaited()

                options = hass.config_entries.options
                form = await options.async_init(entry.entry_id)
                self.assertIs(form["type"], FlowResultType.FORM)
                self.assertEqual(form["step_id"], "connect_account")
                with patch.object(EwaterClient, "read_report", side_effect=CloudAuthError):
                    error = await options.async_configure(form["flow_id"], LOGIN)
                self.assertEqual(error["errors"], {"base": "invalid_auth"})
                self.assertNotIn(CONF_EWATER_ACCOUNT, entry.options)
                result = await options.async_configure(form["flow_id"], LOGIN)
                self.assertIs(result["type"], FlowResultType.CREATE_ENTRY)
                await hass.async_block_till_done()

                ids = entities(hass, entry)
                self.assertEqual({key: ids[key] for key in baseline}, baseline)
                day = await wait_for_state(hass, ids["water_usage_latest_day"], "17.5")
                self.assertEqual(day.attributes["daily_usage_liters"], {"2026-01-03": 17.5})
                self.assertEqual(day.attributes["report_date"], "2026-01-03")
                for period, expected in (("week", "17"), ("month", "17"), ("year", "42")):
                    state = hass.states.get(ids[f"water_usage_{period}"])
                    self.assertEqual(state.state, expected)
                    self.assertEqual(state.attributes["unit_of_measurement"], "L")
                self.assertEqual(
                    hass.states.get(ids["water_usage_year"]).attributes["yearly_usage_liters"],
                    {"2026": 42.8},
                )

                menu = await options.async_init(entry.entry_id)
                self.assertIs(menu["type"], FlowResultType.MENU)
                form = await options.async_configure(
                    menu["flow_id"], {"next_step_id": "connect_account"}
                )
                with patch.object(EwaterClient, "read_report", side_effect=CloudAuthError):
                    error = await options.async_configure(form["flow_id"], {
                        **LOGIN, "password": "bad",
                    })
                self.assertEqual(error["errors"], {"base": "invalid_auth"})
                self.assertEqual(entry.options[CONF_EWATER_ACCOUNT], LOGIN)

                cloud_read.side_effect = CloudError("Could not reach E-water")
                with self.assertLogs("custom_components.imrita_ewater.cloud", logging.ERROR):
                    await entry.runtime_data.cloud.async_refresh()
                unavailable = await wait_for_state(
                    hass, ids["water_usage_latest_day"], STATE_UNAVAILABLE
                )
                self.assertNotIn("daily_usage_liters", unavailable.attributes)
                self.assertEqual(hass.states.get(ids["flow_rate"]).state, "0.5")
                cloud_read.side_effect = None
                await entry.runtime_data.cloud.async_refresh()
                await wait_for_state(hass, ids["water_usage_week"], "17")

            local_read.side_effect = ConnectionError("LAN unavailable")
            async with running_ha(folder) as hass:
                entry, = hass.config_entries.async_entries(DOMAIN)
                await wait_for_state(hass, ids["water_usage_week"], "17")
                await wait_for_state(hass, ids["flow_rate"], STATE_UNAVAILABLE)
                self.assertEqual(entities(hass, entry), ids)
                local_read.side_effect = None
                await entry.runtime_data.async_refresh()
                await wait_for_state(hass, ids["flow_rate"], "0.5")

                options = hass.config_entries.options
                menu = await options.async_init(entry.entry_id)
                form = await options.async_configure(
                    menu["flow_id"], {"next_step_id": "disconnect_account"}
                )
                self.assertIs(form["type"], FlowResultType.FORM)
                before_disconnect = cloud_read.await_count
                result = await options.async_configure(form["flow_id"], {})
                self.assertIs(result["type"], FlowResultType.CREATE_ENTRY)
                await hass.async_block_till_done()
                self.assertNotIn(CONF_EWATER_ACCOUNT, entry.options)
                self.assertIsNone(entry.runtime_data.cloud)
                self.assertEqual(cloud_read.await_count, before_disconnect)
                await wait_for_state(hass, ids["water_usage_week"], STATE_UNAVAILABLE)
                await wait_for_state(hass, ids["flow_rate"], "0.5")

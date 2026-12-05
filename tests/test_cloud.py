"""Verify the vendor report contract without a network or E-water account."""

from datetime import date, timedelta
import unittest
from unittest.mock import AsyncMock, MagicMock

from custom_components.imrita_ewater.cloud import (
    CloudAuthError,
    CloudDeviceError,
    CloudError,
    EwaterClient,
    UsageReport,
    _series,
)
from custom_components.imrita_ewater.const import PRODUCT_ID

MAC = "021122334455"
ACCOUNT_MAC = "02:11:22:33:44:55"
AUTH = {"Success": 1, "Data": {"user_id": "test-id", "access_token": "test-token"}}
DEVICES = {"data": {"devicelist": [{"mac": ACCOUNT_MAC, "product_id": PRODUCT_ID}]}}
REPORT = {
    "Success": True,
    "Data": {
        "monthdata": [
            {"Time": "2026-01-02", "Data": 7.8},
            {"Time": "2026-01-03", "Data": 0},
        ],
        "yeardata": [{"Time": "2026", "Data": 23.6}],
    },
}


class SeriesTests(unittest.TestCase):
    def test_report_windows_and_precision(self):
        days = tuple(
            ((date(2026, 1, 1) + timedelta(days=index)).isoformat(), index + 0.9)
            for index in range(31)
        )
        years = tuple((str(2010 + index), 15.9) for index in range(13))
        report = UsageReport(days, years)
        self.assertEqual(report.week, sum(range(24, 31)))
        self.assertEqual(report.month, sum(range(1, 31)))
        self.assertEqual(report.year, 12 * 15)
        self.assertEqual(report.latest_day, 30.9)

    def test_empty_is_missing_and_zero_is_a_reading(self):
        self.assertIsNone(UsageReport((), ()).week)
        self.assertIsNone(UsageReport((), ()).year)
        daily = _series([{"Time": "2026-01-03", "Data": "0"}])
        self.assertEqual(UsageReport(daily, ()).week, 0)
        self.assertEqual(UsageReport(daily, ()).latest_day, 0)

    def test_invalid_series(self):
        valid = {"Time": "2026-05-01", "Data": 7}
        for rows in (
            None,
            [None],
            [valid, valid],
            [valid, {"Time": "2026-04-30", "Data": 7}],
            [{"Time": "2026-02-30", "Data": 7}],
            [{"Time": "2026-05-01"}],
            [{**valid, "Data": True}],
            [{**valid, "Data": "NaN"}],
            [{**valid, "Data": -1}],
        ):
            with self.subTest(rows=rows), self.assertRaises(CloudError):
                _series(rows)
        with self.assertRaises(CloudError):
            _series([valid], yearly=True)


class ClientTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.session = MagicMock()
        self.client = EwaterClient(self.session, MAC, "test@example.com", "example")

    async def test_links_matching_device_and_reuses_session(self):
        self.client._post = post = AsyncMock(side_effect=[AUTH, DEVICES, REPORT, REPORT])
        report = await self.client.read_report("Etc/GMT-2")
        self.assertEqual(report, await self.client.read_report("Etc/GMT-2"))
        self.assertEqual(report.week, 7)
        self.assertEqual(report.year, 23)
        endpoint, payload, token = post.await_args.args
        self.assertEqual(endpoint, "DeviceStore_RecentDataCurve_All")
        self.assertEqual(payload["DeviceId"], ACCOUNT_MAC)
        self.assertEqual(payload["DataKey"], "accumulated_flow")
        self.assertEqual(payload["TimeZone"], -120)
        self.assertEqual(token, "test-token")
        self.assertEqual(post.await_count, 4)

    async def test_rejects_an_account_with_a_different_device_or_product(self):
        for device in (
            {"mac": "02:11:22:33:44:56", "product_id": PRODUCT_ID},
            {"mac": ACCOUNT_MAC, "product_id": "unknown"},
        ):
            with self.subTest(device=device):
                self.client._post = post = AsyncMock(
                    side_effect=[AUTH, {"data": {"devicelist": [device]}}]
                )
                with self.assertRaises(CloudDeviceError):
                    await self.client.read_report("UTC")
                self.assertEqual(post.await_count, 2)

    async def test_expired_cached_session_signs_in_once(self):
        fresh = {"Success": 1, "Data": {"user_id": "test-id", "access_token": "fresh"}}
        responses = [AUTH, DEVICES, REPORT, {"Success": False}, fresh, DEVICES, REPORT]
        self.client._post = post = AsyncMock(side_effect=responses)
        await self.client.read_report("UTC")
        self.assertEqual((await self.client.read_report("UTC")).latest_day, 0)
        self.assertEqual(post.await_count, 7)
        self.assertEqual(post.await_args.args[-1], "fresh")

    async def test_bad_password_and_temporary_failure_are_distinct(self):
        self.client._post = post = AsyncMock(side_effect=[{"Success": False}])
        with self.assertRaises(CloudAuthError):
            await self.client.read_report("UTC")
        self.assertEqual(post.await_count, 1)

        outage = CloudError("Could not reach E-water")
        post.side_effect = [AUTH, DEVICES, REPORT, outage, REPORT]
        await self.client.read_report("UTC")
        with self.assertRaises(CloudError):
            await self.client.read_report("UTC")
        self.assertEqual((await self.client.read_report("UTC")).week, 7)
        self.assertEqual(post.await_count, 6)

    async def test_request_refuses_redirects_and_sanitizes_errors(self):
        response = self.session.post.return_value.__aenter__.return_value
        response.status = 302
        with self.assertRaisesRegex(CloudError, "E-water returned an HTTP error"):
            await self.client.read_report("UTC")
        self.assertFalse(self.session.post.call_args.kwargs["allow_redirects"])

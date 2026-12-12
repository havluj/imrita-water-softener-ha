"""Read usage reports for a softener linked to an E-water account."""

from asyncio import IncompleteReadError
from dataclasses import dataclass
from datetime import date, datetime, timedelta
import json
import logging
import math
import re
from zoneinfo import ZoneInfo

from aiohttp import ClientError, ClientSession, ClientTimeout

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import CONF_EWATER_ACCOUNT, PRODUCT_ID

_LOGGER = logging.getLogger(__name__)
_BASE_URL = "https://iot.youhone.com/api/user/"
_MAX_RESPONSE_BYTES = 1024 * 1024
_TIMEOUT = ClientTimeout(total=10)


class CloudError(Exception):
    """The E-water request or response failed."""


class CloudAuthError(CloudError):
    """E-water rejected the login or session."""


class CloudDeviceError(CloudError):
    """The account does not contain this supported softener."""


class _ReportRejected(CloudError):
    """The vendor refused a usage request."""


@dataclass(frozen=True)
class UsageReport:
    """Usage volumes in liters, with the original report dates."""

    daily: tuple[tuple[str, float], ...]
    yearly: tuple[tuple[str, float], ...]

    @property
    def week(self) -> int | None:
        """Return the app's Week total."""
        return _app_total(self.daily, 7)

    @property
    def month(self) -> int | None:
        """Return the app's Month total."""
        return _app_total(self.daily, 30)

    @property
    def year(self) -> int | None:
        """Return the app's Year total."""
        return _app_total(self.yearly, 12)

    @property
    def latest_day(self) -> float | None:
        """Return the most recent dated volume reported by E-water."""
        return self.daily[-1][1] if self.daily else None


def _app_total(series: tuple[tuple[str, float], ...], limit: int) -> int | None:
    return sum(int(liters) for _, liters in series[-limit:]) if series else None


def _series(rows: object, *, yearly: bool = False) -> tuple[tuple[str, float], ...]:
    if not isinstance(rows, list):
        raise CloudError("E-water returned a missing usage series")
    readings = []
    previous = ""
    for row in rows:
        try:
            label = row["Time"]
            reading = row["Data"]
            if not isinstance(label, str) or label <= previous:
                raise ValueError
            if yearly:
                if not re.fullmatch(r"[0-9]{4}", label) or not int(label):
                    raise ValueError
            elif date.fromisoformat(label).isoformat() != label:
                raise ValueError
            if isinstance(reading, bool) or not isinstance(reading, (int, float, str)):
                raise ValueError
            liters = float(reading)
            if not math.isfinite(liters) or liters < 0:
                raise ValueError
        except (KeyError, TypeError, ValueError, OverflowError):
            raise CloudError("E-water returned an invalid usage reading") from None
        readings.append((label, liters))
        previous = label
    return tuple(readings)


def _matches_device(device: object, mac: str) -> bool:
    if not isinstance(device, dict) or device.get("product_id") != PRODUCT_ID:
        return False
    device_mac = device.get("mac")
    return (
        isinstance(device_mac, str)
        and device_mac.replace(":", "").replace("-", "").upper() == mac
    )


class EwaterClient:
    """Sign in and read reports for the configured device."""

    def __init__(
        self, session: ClientSession, mac: str, username: str, password: str
    ) -> None:
        self._session = session
        self._mac = mac
        self._username = username
        self._password = password
        self._device_session: tuple[str, str] | None = None

    async def _post(
        self, path: str, data: dict, token: str | None = None
    ) -> dict:
        try:
            async with self._session.post(
                _BASE_URL + path,
                json=data,
                headers={"access_token": token} if token else None,
                allow_redirects=False,
                timeout=_TIMEOUT,
            ) as response:
                if response.status in (401, 403):
                    raise CloudAuthError("E-water rejected sign-in or the session")
                if response.status != 200:
                    raise CloudError("E-water returned an HTTP error")
                try:
                    await response.content.readexactly(_MAX_RESPONSE_BYTES + 1)
                except IncompleteReadError as end:
                    body = end.partial
                else:
                    raise CloudError("E-water response exceeded the size limit")
        except (ClientError, TimeoutError):
            raise CloudError("Could not reach E-water") from None
        try:
            result = json.loads(body)
        except (ValueError, RecursionError):
            raise CloudError("E-water returned invalid JSON") from None
        if not isinstance(result, dict):
            raise CloudError("E-water returned an unexpected response")
        return result

    async def _sign_in(self) -> tuple[str, str]:
        auth = await self._post(
            "user_auth_v2",
            {"corp_id": "imrita", "email": self._username, "password": self._password},
        )
        if auth.get("Success") not in (True, 1, "1", "true"):
            if "Success" in auth:
                raise CloudAuthError("E-water rejected sign-in")
            raise CloudError("E-water returned an unexpected sign-in response")
        data = auth.get("Data")
        if not isinstance(data, dict):
            raise CloudError("E-water returned an invalid session")
        token = data.get("access_token")
        user_id = data.get("user_id")
        if (
            not isinstance(token, str)
            or not re.fullmatch(r"[!-~]{1,8192}", token)
            or not isinstance(user_id, str)
            or not user_id
        ):
            raise CloudError("E-water returned an invalid session")
        result = await self._post("getbdevicelist", {"user_id": user_id}, token)
        device_data = result.get("data")
        devices = device_data.get("devicelist") if isinstance(device_data, dict) else None
        if not isinstance(devices, list):
            raise CloudError("E-water returned an invalid account device list")
        matches = [device for device in devices if _matches_device(device, self._mac)]
        if len(matches) != 1:
            raise CloudDeviceError("E-water account does not identify this softener")
        return token, matches[0]["mac"]

    async def _read_report(self, offset_minutes: int) -> UsageReport:
        if self._device_session is None:
            self._device_session = await self._sign_in()
        token, device_id = self._device_session
        response = await self._post(
            "DeviceStore_RecentDataCurve_All",
            {
                "DataKey": "accumulated_flow",
                "DeviceId": device_id,
                "ProductId": PRODUCT_ID,
                "Searchflag": "",
                "SearchUnit": 0,
                "SearchType": 0,
                "TimeZone": offset_minutes,
            },
            token,
        )
        if response.get("Success") not in (True, 1, "1", "true"):
            raise _ReportRejected("E-water rejected the usage request")
        data = response.get("Data")
        if not isinstance(data, dict):
            raise CloudError("E-water returned an invalid usage report")
        return UsageReport(
            _series(data.get("monthdata")), _series(data.get("yeardata"), yearly=True)
        )

    async def read_report(self, time_zone: str) -> UsageReport:
        """Refresh a rejected cached session once, then retry the report."""
        offset = datetime.now(ZoneInfo(time_zone)).utcoffset()
        if offset is None:
            raise CloudError("Could not determine the E-water report time zone offset")
        offset_minutes = -int(offset.total_seconds() // 60)
        had_session = self._device_session is not None
        try:
            return await self._read_report(offset_minutes)
        except (CloudAuthError, _ReportRejected):
            self._device_session = None
            if not had_session:
                raise
        try:
            return await self._read_report(offset_minutes)
        except (CloudAuthError, _ReportRejected):
            self._device_session = None
            raise


class EwaterCoordinator(DataUpdateCoordinator[UsageReport]):
    """Refresh the vendor report independently of LAN telemetry."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, mac: str) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name="E-water usage report",
            update_interval=timedelta(minutes=30),
            always_update=False,
        )
        self.mac = mac
        account = entry.options[CONF_EWATER_ACCOUNT]
        self.client = EwaterClient(
            async_get_clientsession(hass), mac, account[CONF_USERNAME], account[CONF_PASSWORD],
        )

    async def _async_update_data(self) -> UsageReport:
        try:
            return await self.client.read_report(self.hass.config.time_zone)
        except CloudAuthError:
            raise UpdateFailed(
                "E-water sign-in failed. Update the account in Configure."
            ) from None
        except CloudError as err:
            raise UpdateFailed(str(err)) from None

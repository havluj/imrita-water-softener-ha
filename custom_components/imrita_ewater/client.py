"""Read-only local protocol for the IMRITA IMT-S4."""

import asyncio
from dataclasses import dataclass
from functools import reduce
from operator import xor
import re
import socket

_DEVICE_PORT = 20015
_REPLY_PORT = 20016
_TIMEOUT = 3
_START = bytes.fromhex("807f")
_END = bytes.fromhex("23dc")
_VERSION = bytes.fromhex("0401")
_DISCOVER = 0xA2
_DISCOVER_REPLY = 0xA0
_READ_STATUS = 0xB1
_STATUS_REPLY = 0xC1
_PRODUCT = "978611ef1b6740a49d0378a34db113cd"

# Widths of the device_soft_plus status fields, in bitmap order.
_FIELD_WIDTHS = (
    1, 1, 1, 1, 2, 2, 1, 1, 1, 1,
    1, 1, 2, 2, 2, 2, 1, 1, 2, 1,
    1, 2, 2, 2, 4, 1, 1, 1, 1, 1,
    1, 1, 1, 1, 1, 1, 1, 1, 1, 1,
)
_ALARM_INDEX = 0
_VALVE_INDEX = 1
_WORK_STATE_INDEX = 2
_FLOW_RATE_INDEX = 21
_LOW_POWER_MASK = 0x01
_LEAK_MASK = 0x60  # Micro-leak and leak-related valve closure.
_LOW_SALT_MASK = 0x80
_SETTINGS_MODELS = (
    "S15PLus", "S20PLus", "S30PLus", "S40PLus",
    "EV5PLus", "EV6PLus", "EV7PLus", "EV8PLus",
    "S15", "S20", "S30", "S40", "EV5", "EV6", "EV7", "EV8",
)


class ProtocolError(ValueError):
    """Invalid or incomplete response."""


class UnsupportedDeviceError(Exception):
    """Discovery found a different product."""


class ConnectionError(Exception):
    """The local UDP exchange failed."""


class PortInUseError(ConnectionError):
    """The local UDP reply port could not be bound."""


@dataclass(frozen=True)
class Settings:
    """Device configuration read from the same reply as telemetry."""

    model: str | None = None
    salt_mode: str | None = None
    resin_volume: int | None = None
    water_hardness: int | None = None
    regeneration_time: str | None = None
    regeneration_interval: int | None = None
    refill_duration: int | None = None
    downstream_regeneration_duration: int | None = None
    upstream_regeneration_duration: int | None = None
    rinse_duration: int | None = None
    backwash_duration: int | None = None
    single_use_volume_limit: int | None = None
    single_use_duration_limit: int | None = None
    automatic_water_restore_delay: int | None = None
    automatic_valve_closing_interval: int | None = None
    unit_preference: str | None = None
    device_clock: str | None = None
    device_time_zone: str | None = None


@dataclass(frozen=True)
class Status:
    """Telemetry from one status refresh."""

    flow_rate: float | None = None
    low_salt: bool | None = None
    regenerating: bool | None = None
    valve_open: bool | None = None
    producing_water: bool | None = None
    leak: bool | None = None
    low_power: bool | None = None
    settings: Settings = Settings()


@dataclass(frozen=True)
class _Frame:
    product: str
    mac: str
    command: int
    payload: bytes


def _request(product: str, mac: str, command: int) -> bytes:
    body = _VERSION + b"\x20" + product.encode("ascii") + b"\x0c" + mac.encode("ascii")
    body += bytes((command,))
    content = (len(body) + 3).to_bytes(2, "big") + body
    return _START + content + bytes((reduce(xor, content),)) + _END


def _parse_frame(packet: bytes) -> _Frame:
    if (
        len(packet) < 56
        or packet[:2] != _START
        or packet[-2:] != _END
        or int.from_bytes(packet[2:4], "big") != len(packet) - 4
        or packet[4:6] != _VERSION
        or packet[6] != 32
        or packet[39] != 12
        or reduce(xor, packet[2:-3]) != packet[-3]
    ):
        raise ProtocolError("Invalid UDP frame")

    if not re.fullmatch(rb"[0-9a-fA-F]{32}", packet[7:39]) or not re.fullmatch(
        rb"[0-9a-fA-F]{12}", packet[40:52]
    ):
        raise ProtocolError("Invalid device identity")

    return _Frame(
        packet[7:39].decode("ascii").lower(),
        packet[40:52].decode("ascii").upper(),
        packet[52],
        packet[53:-3],
    )


def parse_status(payload: bytes) -> Status:
    """Decode a status payload and preserve absent fields."""
    bitmap_size = 5
    if len(payload) < bitmap_size:
        raise ProtocolError("Missing status bitmap")

    bitmap = int.from_bytes(payload[:bitmap_size], "big")
    offset = bitmap_size
    fields: dict[int, int] = {}
    for index, width in enumerate(_FIELD_WIDTHS):
        if bitmap & (1 << index):
            end = offset + width
            if end > len(payload):
                raise ProtocolError("Truncated status field")
            fields[index] = int.from_bytes(payload[offset:end], "big")
            offset = end
    if offset != len(payload):
        raise ProtocolError("Unexpected trailing status data")

    flow_rate = fields.get(_FLOW_RATE_INDEX)
    alarm = fields.get(_ALARM_INDEX)
    valve = fields.get(_VALVE_INDEX)
    work_state = fields.get(_WORK_STATE_INDEX)
    known_work_state = work_state in (0, 1, 2, 3)
    return Status(
        flow_rate=flow_rate / 10 if flow_rate is not None else None,
        low_salt=bool(alarm & _LOW_SALT_MASK) if alarm is not None else None,
        regenerating=work_state == 3 if known_work_state else None,
        valve_open=bool(valve) if valve is not None else None,
        producing_water=work_state == 2 if known_work_state else None,
        leak=bool(alarm & _LEAK_MASK) if alarm is not None else None,
        low_power=bool(alarm & _LOW_POWER_MASK) if alarm is not None else None,
        settings=_parse_settings(fields),
    )


def _clock_time(raw: int | None) -> str | None:
    if raw is None:
        return None
    hour, minute = divmod(raw, 256)
    if hour < 24 and minute < 60:
        return f"{hour:02d}:{minute:02d}"
    return None


def _parse_settings(fields: dict[int, int]) -> Settings:
    model = fields.get(17, len(_SETTINGS_MODELS))
    time_zone = fields.get(26, 128)
    # The app encodes UTC+0 as 248 and wraps the byte at UTC+8.
    utc_offset = (time_zone + 20) % 256 - 12
    return Settings(
        model=_SETTINGS_MODELS[model] if model < len(_SETTINGS_MODELS) else None,
        salt_mode={0: "wet_salt", 1: "dry_salt"}.get(fields.get(27, -1)),
        resin_volume=fields.get(3),
        water_hardness=fields.get(4),
        regeneration_time=_clock_time(fields.get(5)),
        regeneration_interval=fields.get(6),
        refill_duration=fields.get(7),
        downstream_regeneration_duration=fields.get(8),
        upstream_regeneration_duration=fields.get(28),
        rinse_duration=fields.get(10),
        backwash_duration=fields.get(11),
        single_use_volume_limit=fields.get(12),
        single_use_duration_limit=fields.get(13),
        automatic_water_restore_delay=fields.get(14),
        automatic_valve_closing_interval=fields.get(15),
        unit_preference={0: "metric", 1: "us_customary"}.get(fields.get(9, -1)),
        device_clock=_clock_time(fields.get(18)),
        device_time_zone=f"UTC{utc_offset:+d}" if utc_offset <= 12 else None,
    )


class ImritaClient:
    """Send directed discovery and status requests over the local network."""

    def __init__(self) -> None:
        self._reply_port_lock = asyncio.Lock()

    async def discover(self, host: str) -> str:
        """Discover the supported product at an IPv4 address and return its MAC."""
        frame = await self._exchange(
            host, _request("f" * 32, "F" * 12, _DISCOVER), _DISCOVER_REPLY
        )
        if frame.product != _PRODUCT or frame.mac in {"0" * 12, "F" * 12}:
            raise UnsupportedDeviceError
        return frame.mac

    async def read_status(self, host: str, mac: str) -> Status:
        """Read a single status response belonging to the configured softener."""
        frame = await self._exchange(
            host, _request(_PRODUCT, mac, _READ_STATUS), _STATUS_REPLY, mac
        )
        return parse_status(frame.payload)

    async def _exchange(
        self, host: str, request: bytes, reply_command: int, mac: str | None = None
    ) -> _Frame:
        loop = asyncio.get_running_loop()
        async with self._reply_port_lock:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
                sock.setblocking(False)
                try:
                    sock.bind(("", _REPLY_PORT))
                except OSError as err:
                    raise PortInUseError("Cannot bind UDP reply port 20016") from err

                try:
                    async with asyncio.timeout(_TIMEOUT):
                        await loop.sock_sendto(sock, request, (host, _DEVICE_PORT))
                        while True:
                            packet, (sender, _) = await loop.sock_recvfrom(sock, 1024)
                            if sender != host:
                                continue
                            try:
                                frame = _parse_frame(packet)
                            except ProtocolError:
                                continue
                            if frame.command != reply_command:
                                continue
                            if mac is None or (frame.mac == mac and frame.product == _PRODUCT):
                                return frame
                except (TimeoutError, OSError) as err:
                    raise ConnectionError("No matching UDP response from the softener") from err

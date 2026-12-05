"""Synthetic IMT-S4 status and packet tests."""

from functools import reduce
from operator import xor
from unittest import TestCase

from custom_components.imrita_ewater.client import (
    ProtocolError,
    Settings,
    Status,
    _parse_frame,
    _request,
    parse_status,
)


def status_payload(bitmap: int, data: bytes = b"") -> bytes:
    return bitmap.to_bytes(5, "big") + data


class StatusTests(TestCase):
    def test_scales_flow_and_decodes_regeneration_and_low_salt(self) -> None:
        bitmap = (1 << 21) | (1 << 2) | 1
        self.assertEqual(
            parse_status(status_payload(bitmap, b"\x80\x03\x00\x7b")),
            Status(
                flow_rate=12.3,
                low_salt=True,
                regenerating=True,
                producing_water=False,
                leak=False,
                low_power=False,
            ),
        )

    def test_zero_and_false_are_valid_readings(self) -> None:
        bitmap = (1 << 21) | (1 << 2) | 1
        self.assertEqual(
            parse_status(status_payload(bitmap, b"\x01\x02\x00\x00")),
            Status(
                flow_rate=0.0,
                low_salt=False,
                regenerating=False,
                producing_water=True,
                leak=False,
                low_power=True,
            ),
        )

    def test_decodes_all_operating_modes(self) -> None:
        for mode in range(4):
            with self.subTest(mode=mode):
                result = parse_status(status_payload(1 << 2, bytes((mode,))))
                self.assertEqual(
                    result,
                    Status(regenerating=mode == 3, producing_water=mode == 2),
                )

    def test_valve_position_is_independent_of_operating_mode(self) -> None:
        bitmap = (1 << 1) | (1 << 2)
        for valve, mode in ((0, 3), (1, 2)):
            with self.subTest(valve=valve, mode=mode):
                result = parse_status(status_payload(bitmap, bytes((valve, mode))))
                self.assertEqual(
                    result,
                    Status(
                        valve_open=bool(valve),
                        regenerating=mode == 3,
                        producing_water=mode == 2,
                    ),
                )

    def test_distinguishes_leak_alarms_from_other_alarm_bits(self) -> None:
        for alarm, leaking in ((0x1E, False), (0x20, True), (0x40, True), (0xE1, True)):
            with self.subTest(alarm=alarm):
                self.assertEqual(
                    parse_status(status_payload(1, bytes((alarm,)))),
                    Status(
                        leak=leaking,
                        low_salt=bool(alarm & 0x80),
                        low_power=bool(alarm & 1),
                    ),
                )

    def test_missing_and_unknown_values(self) -> None:
        self.assertEqual(parse_status(status_payload(0)), Status())
        self.assertEqual(parse_status(status_payload(1 << 2, b"\xff")), Status())

    def test_skips_other_fields_without_shifting_telemetry(self) -> None:
        bitmap = (1 << 24) | (1 << 21) | (1 << 4)
        self.assertEqual(
            parse_status(status_payload(bitmap, bytes.fromhex("0020001e000000a0"))),
            Status(flow_rate=3.0, settings=Settings(water_hardness=32)),
        )

    def test_decodes_all_settings(self) -> None:
        indices = (*range(3, 16), 17, 18, 26, 27, 28)
        bitmap = sum(1 << index for index in indices)
        data = bytes.fromhex(
            "18 012c 031e 0e 09 07 00 04 06 01f4 0028 0023 0005 0b 0f2d f9 01 0c"
        )
        self.assertEqual(
            parse_status(status_payload(bitmap, data)).settings,
            Settings(
                model="S40",
                salt_mode="dry_salt",
                resin_volume=24,
                water_hardness=300,
                regeneration_time="03:30",
                regeneration_interval=14,
                refill_duration=9,
                downstream_regeneration_duration=7,
                upstream_regeneration_duration=12,
                rinse_duration=4,
                backwash_duration=6,
                single_use_volume_limit=500,
                single_use_duration_limit=40,
                automatic_water_restore_delay=35,
                automatic_valve_closing_interval=5,
                unit_preference="metric",
                device_clock="15:45",
                device_time_zone="UTC+1",
            ),
        )

    def test_settings_validate_values_independently(self) -> None:
        indices = (3, 5, 6, 9, 17, 18, 26, 27)
        bitmap = sum(1 << index for index in indices)
        data = bytes.fromhex("00 1800 00 ff ff 003c 05 ff")
        self.assertEqual(
            parse_status(status_payload(bitmap, data)).settings,
            Settings(resin_volume=0, regeneration_interval=0),
        )

    def test_settings_with_us_display_keep_metric_wire_values(self) -> None:
        indices = (3, 4, 5, 9, 12, 27)
        bitmap = sum(1 << index for index in indices)
        data = bytes.fromhex("20 012c 0000 01 00c8 00")
        self.assertEqual(
            parse_status(status_payload(bitmap, data)).settings,
            Settings(
                resin_volume=32,
                water_hardness=300,
                regeneration_time="00:00",
                unit_preference="us_customary",
                single_use_volume_limit=200,
                salt_mode="wet_salt",
            ),
        )

    def test_settings_decode_time_zone_wrap_and_boundaries(self) -> None:
        cases = ((236, "UTC-12"), (248, "UTC+0"), (0, "UTC+8"), (4, "UTC+12"),
                 (235, None), (5, None))
        for raw, expected in cases:
            with self.subTest(raw=raw):
                settings = parse_status(status_payload(1 << 26, bytes((raw,)))).settings
                self.assertEqual(settings.device_time_zone, expected)

    def test_rejects_malformed_status(self) -> None:
        cases = (b"\x00", status_payload(1 << 21, b"\x00"), status_payload(0, b"\x00"))
        for payload in cases:
            with self.subTest(payload=payload), self.assertRaises(ProtocolError):
                parse_status(payload)


class FrameTests(TestCase):
    def setUp(self) -> None:
        self.product = "0123456789abcdef0123456789abcdef"
        self.mac = "020000000001"
        self.payload = status_payload(1, b"\x80")
        body = (
            bytes.fromhex("040120")
            + self.product.encode()
            + b"\x0c"
            + self.mac.encode()
            + b"\xc1"
            + self.payload
        )
        content = (len(body) + 3).to_bytes(2, "big") + body
        self.packet = b"\x80\x7f" + content + bytes((reduce(xor, content),)) + b"\x23\xdc"

    def test_decodes_response_identity_and_payload(self) -> None:
        frame = _parse_frame(self.packet)
        self.assertEqual(frame.product, self.product)
        self.assertEqual(frame.mac, self.mac)
        self.assertEqual(frame.command, 0xC1)
        self.assertEqual(frame.payload, self.payload)

    def test_encodes_an_empty_read_status_request(self) -> None:
        request = _request(self.product, self.mac, 0xB1)
        self.assertEqual(len(request), 56)
        self.assertEqual(request[:7], bytes.fromhex("807f0034040120"))
        self.assertEqual(request[52], 0xB1)
        self.assertEqual(request[-3], reduce(xor, request[2:-3]))
        self.assertEqual(request[-2:], b"\x23\xdc")

    def test_rejects_invalid_framing(self) -> None:
        bad_checksum = self.packet[:-3] + bytes((self.packet[-3] ^ 1,)) + self.packet[-2:]
        for packet in (self.packet[:-1], bad_checksum, b"\x00" + self.packet[1:]):
            with self.subTest(packet=packet), self.assertRaises(ProtocolError):
                _parse_frame(packet)

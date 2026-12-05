"""Synthetic IMT-S4 status and packet tests."""

from functools import reduce
from operator import xor
from unittest import TestCase

from custom_components.imrita_ewater.client import (
    ProtocolError,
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
            Status(flow_rate=12.3, low_salt=True, regenerating=True),
        )

    def test_zero_and_false_are_valid_readings(self) -> None:
        bitmap = (1 << 21) | (1 << 2) | 1
        self.assertEqual(
            parse_status(status_payload(bitmap, b"\x01\x02\x00\x00")),
            Status(flow_rate=0.0, low_salt=False, regenerating=False),
        )

    def test_missing_and_unknown_values(self) -> None:
        self.assertEqual(parse_status(status_payload(0)), Status())
        self.assertEqual(parse_status(status_payload(1 << 2, b"\xff")), Status())

    def test_skips_other_fields_without_shifting_telemetry(self) -> None:
        bitmap = (1 << 24) | (1 << 21) | (1 << 4)
        self.assertEqual(
            parse_status(status_payload(bitmap, bytes.fromhex("0020001e000000a0"))),
            Status(flow_rate=3.0),
        )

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

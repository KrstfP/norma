import struct

import numpy as np
import pytest

from sdrlab.adapters.inbound.web.displays import _Display
from sdrlab.adapters.inbound.web.messages import decode_ack, encode_line
from sdrlab.core.domain import SpectrumLine


def test_unit_004_a_line_has_one_byte_per_point() -> None:
    levels = np.full(2048, -100.0)
    levels[:5] = [3.0, 0.0, -10.5, -127.5, -200.0]
    message = encode_line(SpectrumLine(7, 1.5, 100_000_000, 2_400_000, 28.0, levels))
    assert len(message) == 2080
    header = struct.unpack("<BBHIddIf", message[:32])
    assert header == (1, 1, 2048, 7, 1500.0, 100_000_000.0, 2_400_000, 28.0)
    assert list(message[32:38]) == [0, 0, 21, 255, 255, 200]


@pytest.mark.parametrize(
    ("text", "number"),
    [
        ('{"type": "ack", "line_number": 12}', 12),
        ('{"type": "ack", "line_number": "12"}', None),
        ('{"type": "ack", "line_number": 12.0}', None),
        ('{"type": "ack", "line_number": true}', None),
        ('{"type": "ack"}', None),
        ('{"type": "tune", "line_number": 12}', None),
        ("[]", None),
        ("not json", None),
    ],
)
def test_only_acks_are_understood(text: str, number: int | None) -> None:
    assert decode_ack(text) == number


def test_a_silent_browser_gets_ten_lines_then_the_newest() -> None:
    display = _Display()
    for number in range(100):
        display.offer(number, bytes([number]))
    assert list(display.lines) == [bytes([n]) for n in range(10)]
    assert not display.confirm(-1)
    assert display.confirm(9)
    assert not display.confirm(9)
    display.offer(100, b"new")
    assert display.lines[-1] == b"new"

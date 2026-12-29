import json
import struct

import numpy as np
import pytest

from sdrlab.adapters.inbound.web.displays import Displays, _Display
from sdrlab.adapters.inbound.web.messages import decode_ack, encode_line
from sdrlab.core.domain import ReceiverLimits, SourceFailure, SpectrumLine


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


class Source:
    kind = "rtlsdr"  # no limits before its first opening


def test_the_state_tells_a_missing_receiver_before_any_line() -> None:
    displays = Displays(Source(), follower=None)
    displays.publish_failure(SourceFailure(True, "SDR not found"), 0)
    state = json.loads(displays._state)
    assert state["source"]["error"] == {"code": "absent", "message": "SDR not found"}
    assert state["limits"] is state["center_frequency_hz"] is state["gain_db"] is None


def test_a_failure_drops_the_lines_that_wait_then_a_line_ends_it() -> None:
    source = Source()
    source.limits = ReceiverLimits(1000, 2000, (0.0, 9.0))
    displays, display = Displays(source, follower=None), _Display()
    displays._connected.add(display)

    def publish(number: int) -> None:
        displays.publish(SpectrumLine(number, 1.5, 1500, 100, 9.0, np.zeros(2048)), True, 7)

    for number in range(10):
        publish(number)
    for _ in range(4):
        display.lines.popleft()  # sent
    before = json.loads(displays._state)
    displays.publish_failure(SourceFailure(False, "busy"), 7)
    during = json.loads(displays._state)
    assert during["source"]["error"] == {"code": "failed", "message": "busy"}
    assert (during["center_frequency_hz"], during["gain_db"]) == (1500, 9.0)
    assert (during["saturated"], during["lost_samples"]) == (False, 7)
    assert not display.lines

    # Only the 4 lines that left still wait for a confirmation.
    for number in range(10, 20):
        publish(number)
    assert len(display.lines) == 6
    after = json.loads(displays._state)
    assert after["source"]["error"] is None
    assert before["reception"] != during["reception"] == after["reception"]

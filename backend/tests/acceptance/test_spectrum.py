"""Story 1: the reference signal is received at the right frequency, level and rate."""

import functools

import numpy as np
import pytest

from harness import LINES_PER_SECOND, POINTS, Display, Line, SdrLab

# Reference signal of the story: frequency in Hz -> level in dBFS.
CARRIERS = {99_700_000: -60.0, 100_600_000: -40.0}
CENTER_FREQUENCY_HZ = 100_000_000
SAMPLE_RATE_HZ = 2_400_000
POINT_HZ = SAMPLE_RATE_HZ / POINTS


def expected_point(frequency_hz: int) -> int:
    return POINTS // 2 + round((frequency_hz - CENTER_FREQUENCY_HZ) / POINT_HZ)


@functools.cache
def receive_200_lines() -> list[Line]:
    with SdrLab() as app, Display(app) as display:
        lines = display.read(seconds=20, count=200)
    assert len(lines) == 200
    return lines


# Red scaffold: awaiting the implementation of story 1.
@pytest.mark.skip(reason="red: story 1 is not implemented yet")
def test_1_1_api_001_carriers_are_at_their_frequency_and_level() -> None:
    """[P1] E01-REQ-02, E01-REQ-03"""
    for line in receive_200_lines():
        for frequency_hz, level_dbfs in CARRIERS.items():
            start = expected_point(frequency_hz) - 50
            peak = start + int(np.argmax(line.levels_dbfs[start : start + 101]))
            assert line.frequency_hz(peak) == pytest.approx(frequency_hz, abs=POINT_HZ)
            assert line.levels_dbfs[peak] == pytest.approx(level_dbfs, abs=2)


# Red scaffold: awaiting the implementation of story 1.
@pytest.mark.skip(reason="red: story 1 is not implemented yet")
def test_1_1_api_002_nothing_else_rises_above_minus_80_dbfs() -> None:
    """[P1] E01-REQ-02, E01-REQ-03"""
    elsewhere = np.ones(POINTS, bool)
    for frequency_hz in CARRIERS:
        point = expected_point(frequency_hz)
        elsewhere[point - 5 : point + 6] = False
    for line in receive_200_lines():
        assert line.levels_dbfs[elsewhere].max() <= -80


# Red scaffold: awaiting the implementation of story 1.
@pytest.mark.skip(reason="red: story 1 is not implemented yet")
def test_1_1_api_003_200_lines_arrive_in_10_seconds() -> None:
    """[P1] E01-REQ-01"""
    with SdrLab() as app, Display(app) as display:
        first = display.read(seconds=5, count=1)
        lines = display.read(seconds=10)
    assert len(lines) == pytest.approx(10 * LINES_PER_SECOND, rel=0.1)
    numbers = [line.number for line in first + lines]
    assert numbers == list(range(numbers[0], numbers[0] + len(numbers)))

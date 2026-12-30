from dataclasses import replace

import numpy as np
import pytest

from sdrlab.bootstrap import Settings
from sdrlab.core.domain import POINTS, IqBlock, LineBuilder

RATE = 2_400_000
CENTER = 100_000_000
LINE_SAMPLES = RATE // 20
POINT_HZ = RATE / POINTS


def carrier(frequency_hz: float, level_dbfs: float, count: int = LINE_SAMPLES) -> np.ndarray:
    n = np.arange(count)
    return 10 ** (level_dbfs / 20) * np.exp(2j * np.pi * (frequency_hz - CENTER) / RATE * n)


def block(signal: np.ndarray, lost: int = 0, sample_format: str = "cf32_le") -> IqBlock:
    samples = np.empty(2 * len(signal))
    samples[0::2], samples[1::2] = signal.real, signal.imag
    if sample_format == "ci16_le":
        samples = np.round(samples * 32768).astype("<i2")
    elif sample_format == "cu8":
        samples = np.clip(np.round(samples * 127.5 + 127.5), 0, 255).astype(np.uint8)
    else:
        samples = samples.astype("<f4")
    return IqBlock(samples, sample_format, CENTER, RATE, 28.0, lost)


def levels_of(signal: np.ndarray, sample_format: str = "cf32_le") -> np.ndarray:
    [line] = LineBuilder(8).add(block(signal, sample_format=sample_format), 0.0)
    return line.levels_dbfs


@pytest.mark.parametrize("sample_format", ["cu8", "ci16_le", "cf32_le"])
def test_unit_001_carrier_on_a_point_has_its_level(sample_format: str) -> None:
    levels = levels_of(carrier(100_600_000, -20), sample_format)
    assert np.argmax(levels) == 1536
    # Rounding a periodic signal to 8 bits shifts its level by 0.17 dB.
    assert levels[1536] == pytest.approx(-20, abs=0.3)


def test_unit_002_carrier_between_two_points_stays_within_2_db() -> None:
    levels = levels_of(carrier(100_600_000 + POINT_HZ / 2, -40))
    assert np.argmax(levels) in (1536, 1537)
    assert levels.max() == pytest.approx(-40, abs=2)


def test_unit_003_frequencies_ascend() -> None:
    levels = levels_of(carrier(100_600_000, -40) + carrier(99_700_000, -60))
    assert levels[768] == pytest.approx(-60, abs=0.1)
    assert levels[1536] == pytest.approx(-40, abs=0.1)
    assert max(levels[1280], levels[512]) < -100  # the mirrored places are empty


def test_a_strong_carrier_does_not_hide_a_weak_neighbour() -> None:
    levels = levels_of(carrier(100_600_300, -10) + carrier(100_600_000 + 10 * POINT_HZ, -80))
    assert levels[1546] == pytest.approx(-80, abs=1)
    assert levels[1543] < -90


def test_lines_do_not_depend_on_the_size_of_the_blocks() -> None:
    noise = np.random.default_rng(1).normal(0, 0.01, (2, 3 * LINE_SAMPLES))
    signal = noise[0] + 1j * noise[1]
    whole = LineBuilder(8).add(block(signal), 10.0)
    builder = LineBuilder(8)
    pieces = [
        line
        for start in range(0, len(signal), 7001)
        for line in builder.add(
            block(signal[start : start + 7001]), 10.0 - max(0, len(signal) - start - 7001) / RATE
        )
    ]
    assert [line.number for line in whole] == [line.number for line in pieces] == [0, 1, 2]
    for one, other in zip(whole, pieces, strict=True):
        assert one.levels_dbfs == pytest.approx(other.levels_dbfs, abs=1e-6)
        assert one.time_s == pytest.approx(other.time_s, abs=1e-6)
    assert [line.time_s for line in whole] == pytest.approx([9.90, 9.95, 10.0])


def test_no_fft_spans_a_restart() -> None:
    signal = carrier(100_600_300, -10)
    builder = LineBuilder(8)
    assert builder.add(block(signal[:46_000]), 0.0) == []
    restart = replace(block(-signal), restarted=True)
    [line] = builder.add(restart, 0.0)
    assert np.median(line.levels_dbfs) < -100


def test_no_fft_spans_a_loss() -> None:
    # The phase jumps at the loss: an FFT across it would spread the carrier over the spectrum.
    signal = carrier(100_600_300, -10)
    builder = LineBuilder(8)
    assert builder.add(block(signal[:46_000]), 0.0) == []
    [line] = builder.add(block(-signal[: LINE_SAMPLES - 47_000], lost=1000), 1.0)
    assert np.delete(line.levels_dbfs, slice(1526, 1548)).max() < -90
    assert line.time_s == pytest.approx(1.0)


def test_a_long_loss_produces_no_empty_line() -> None:
    builder = LineBuilder(8)
    signal = carrier(100_600_000, -40)
    first = builder.add(block(signal), 0.0)
    after = builder.add(block(signal, lost=10 * LINE_SAMPLES), 0.55)
    assert [line.number for line in first + after] == [0, 1]
    assert after[0].levels_dbfs[1536] == pytest.approx(-40, abs=0.1)


def test_the_default_ffts_see_a_burst_anywhere_in_the_line() -> None:
    # Full coverage of the signal (AD-11): a 1 ms burst never falls between two FFTs.
    for start in range(0, LINE_SAMPLES - 2400, 1777):
        signal = np.zeros(LINE_SAMPLES, complex)
        signal[start : start + 2400] = carrier(100_600_000, -10, 2400)
        [line] = LineBuilder(Settings().ffts_per_line).add(block(signal), 0.0)
        assert line.levels_dbfs[1536] > -45


def test_a_line_needs_at_least_one_fft() -> None:
    with pytest.raises(ValueError):
        LineBuilder(0)


def test_a_line_shorter_than_one_fft_is_refused() -> None:
    slow = IqBlock(np.zeros(2000, "<f4"), "cf32_le", CENTER, 20_000, 0.0, 0)
    with pytest.raises(ValueError, match="too short"):
        LineBuilder(1).add(slow, 0.0)


def test_unknown_sample_format_is_refused() -> None:
    samples = np.zeros(2 * LINE_SAMPLES)
    with pytest.raises(ValueError, match="cf64"):
        LineBuilder(8).add(IqBlock(samples, "cf64", CENTER, RATE, 0.0, 0), 0.0)

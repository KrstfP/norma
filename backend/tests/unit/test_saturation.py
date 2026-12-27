import numpy as np
import pytest

from sdrlab.core.domain import IqBlock, SaturationMeter
from sdrlab.core.domain.saturation import count_clipped

RATE = 100_000


def block(clipped: int, *, samples: int = 10_000, gain_db: float = 28.0) -> IqBlock:
    values = np.zeros(2 * samples, "<i2")
    values[0 : 2 * clipped : 2] = 32767
    return IqBlock(values, "ci16_le", 100_000_000, RATE, gain_db, 0)


@pytest.mark.parametrize(
    ("sample_format", "dtype", "low", "high", "inside"),
    [
        ("cu8", np.uint8, 0, 255, 254),
        ("ci16_le", "<i2", -32768, 32767, 32766),
        ("cf32_le", "<f4", -1.0, 1.0, 0.999),
    ],
)
def test_a_sample_at_a_stop_counts_once(sample_format, dtype, low, high, inside) -> None:
    # Four samples: both stops, I alone, Q alone, none.
    samples = np.array([low, high, high, inside, inside, low, inside, inside], dtype)
    assert count_clipped(IqBlock(samples, sample_format, 0, RATE, 0.0, 0)) == 3


def test_saturation_starts_at_one_percent_of_the_last_second() -> None:
    meter = SaturationMeter()
    assert not any(meter.add(block(0)) for _ in range(9))
    assert not meter.add(block(999))
    assert not meter.add(block(0))
    assert meter.add(block(1))  # 1 000 of the last 100 000 samples
    # The first burst is two blocks old: it leaves the window eight blocks later.
    assert [meter.add(block(0)) for _ in range(9)] == [True] * 7 + [False] * 2


def test_a_new_setting_starts_a_new_measure() -> None:
    meter = SaturationMeter()
    assert meter.add(block(10_000))
    assert not meter.add(block(0, gain_db=20.0))

import numpy as np

from sdrlab.adapters.outbound.simulated import SAMPLES_PER_BLOCK, SimulatedSource
from sdrlab.core.domain import ReceiverSettings


def spectrum(source: SimulatedSource) -> np.ndarray:
    """Level in dBFS of each frequency over four blocks: a phase jump would spread a carrier."""
    raw = np.concatenate([source._samples(source.settings) for _ in range(4)]) / 32768
    samples = raw[0::2] + 1j * raw[1::2]
    window = np.blackman(len(samples))
    return 20 * np.log10(np.abs(np.fft.fft(samples * window)) / window.sum() + 1e-20)


def test_a_carrier_goes_on_without_a_jump_between_blocks() -> None:
    source = SimulatedSource()
    # Neither carrier completes whole cycles in a block at this frequency.
    source.apply(ReceiverSettings(100_300_007, 28.0))
    levels = spectrum(source)
    points = 4 * SAMPLES_PER_BLOCK
    peak = round((100_600_000 - 100_300_007) / 2_400_000 * points)
    assert abs(levels[peak - 1 : peak + 2].max() + 40) < 1.5
    around = np.r_[levels[peak - 200 : peak - 10], levels[peak + 10 : peak + 200]]
    assert around.max() < -90


def test_the_default_band_does_not_saturate() -> None:
    source = SimulatedSource()
    source.apply(ReceiverSettings(100_000_000, 64.0))
    assert np.abs(source._samples(source.settings).astype(int)).max() < 32767

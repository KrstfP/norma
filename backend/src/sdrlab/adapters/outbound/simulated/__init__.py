"""Simulated receiver: two carriers over noise, in real time, without any hardware."""

import time

import numpy as np

from ....core.domain import IqBlock, ReceiverLimits, ReceiverSettings

SAMPLE_RATE_HZ = 2_400_000
SAMPLES_PER_BLOCK = 65_536

# Levels at the reference gain.
REFERENCE_GAIN_DB = 28.0
# Placed asymmetrically around 100 MHz, so that a reversed spectrum shows.
CARRIERS_DBFS = {100_600_000: -40.0, 99_700_000: -60.0}
# Total power over the band: about -92 dBFS on each point of the spectrum (AD-13).
NOISE_DBFS = -62.0

_NOISE_SAMPLES = 1 << 20
_MAX_DELAY_S = 1.0
_FULL_SCALE = 32768


class _Carrier:
    """A complex sinusoid whose phase goes on from one block to the next."""

    def __init__(self, offset_hz: int, level_dbfs: float) -> None:
        cycles = offset_hz / SAMPLE_RATE_HZ * np.arange(SAMPLES_PER_BLOCK)
        amplitude = 10 ** (level_dbfs / 20) * _FULL_SCALE
        self._first_block = (amplitude * np.exp(2j * np.pi * cycles)).astype(np.complex64)
        self._cycles_per_block = offset_hz * SAMPLES_PER_BLOCK % SAMPLE_RATE_HZ / SAMPLE_RATE_HZ
        self._phase = 0.0  # in cycles

    def next_block(self) -> np.ndarray:
        # Turning a computed block is much cheaper than computing a sinusoid again.
        block = self._first_block * np.complex64(np.exp(2j * np.pi * self._phase))
        self._phase = (self._phase + self._cycles_per_block) % 1
        return block


class SimulatedSource:
    kind = "simulated"
    # The gain goes higher than on a real receiver: at 50 dB, nothing would saturate.
    limits = ReceiverLimits(24_000_000, 1_766_000_000, tuple(float(g) for g in range(0, 81, 2)))

    def __init__(self, seed: int = 1) -> None:
        self.settings = ReceiverSettings(100_000_000, REFERENCE_GAIN_DB)
        self._random = np.random.default_rng(seed)
        self._tuned_hz: int | None = None
        self._carriers: list[_Carrier] = []

        # Drawing fresh noise for every block would cost most of a core on small machines.
        deviation = np.sqrt(10 ** (NOISE_DBFS / 10) / 2) * _FULL_SCALE
        noise = self._random.normal(0, deviation, 2 * _NOISE_SAMPLES).astype(np.float32)
        self._noise = noise.view(np.complex64)
        self._next_block_s = 0.0

    def open(self) -> None:
        self._next_block_s = time.monotonic()

    def apply(self, settings: ReceiverSettings) -> None:
        self.settings = settings  # replaced at once: a block never mixes two settings

    def read_block(self) -> IqBlock:
        self._next_block_s += SAMPLES_PER_BLOCK / SAMPLE_RATE_HZ
        delay_s = self._next_block_s - time.monotonic()
        if delay_s > 0:
            time.sleep(delay_s)
        elif delay_s < -_MAX_DELAY_S:
            # The computer slept: carry on from now instead of replaying the past.
            self._next_block_s = time.monotonic()

        settings = self.settings
        return IqBlock(
            samples=self._samples(settings),
            sample_format="ci16_le",
            center_frequency_hz=settings.center_frequency_hz,
            sample_rate_hz=SAMPLE_RATE_HZ,
            gain_db=settings.gain_db,
            lost_samples=0,
        )

    def _samples(self, settings: ReceiverSettings) -> np.ndarray:
        """Amplify everything, then clip: false signals come from the clipping alone."""
        if settings.center_frequency_hz != self._tuned_hz:
            self._tuned_hz = settings.center_frequency_hz
            offsets = {hz - self._tuned_hz: level for hz, level in CARRIERS_DBFS.items()}
            # A receiver filters out what is outside of its band.
            self._carriers = [
                _Carrier(offset_hz, level)
                for offset_hz, level in offsets.items()
                if abs(offset_hz) < SAMPLE_RATE_HZ / 2
            ]
        start = self._random.integers(len(self._noise) - SAMPLES_PER_BLOCK)
        signal = self._noise[start : start + SAMPLES_PER_BLOCK].copy()
        for carrier in self._carriers:
            signal += carrier.next_block()
        values = signal.view(np.float32)
        values *= 10 ** ((settings.gain_db - REFERENCE_GAIN_DB) / 20)
        return np.clip(np.round(values), -_FULL_SCALE, _FULL_SCALE - 1).astype("<i2")

    def close(self) -> None:
        pass

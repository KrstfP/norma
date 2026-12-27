"""Simulated receiver: two carriers over noise, in real time, without any hardware."""

import time

import numpy as np

from ....core.domain import IqBlock

CENTER_FREQUENCY_HZ = 100_000_000
SAMPLE_RATE_HZ = 2_400_000
GAIN_DB = 28.0
SAMPLES_PER_BLOCK = 65_536

# Placed asymmetrically, so that a reversed spectrum shows.
CARRIERS_DBFS = {100_600_000: -40.0, 99_700_000: -60.0}
# Total power over the band: about -92 dBFS on each point of the spectrum (AD-13).
NOISE_DBFS = -62.0

_NOISE_SAMPLES = 1 << 20
_MAX_DELAY_S = 1.0


class SimulatedSource:
    kind = "simulated"

    def __init__(self, seed: int = 1) -> None:
        self._random = np.random.default_rng(seed)

        # Both carriers complete whole cycles in a block, so this block repeats without a jump.
        n = np.arange(SAMPLES_PER_BLOCK)
        carriers = sum(
            10 ** (level / 20)
            * np.exp(2j * np.pi * (frequency - CENTER_FREQUENCY_HZ) / SAMPLE_RATE_HZ * n)
            for frequency, level in CARRIERS_DBFS.items()
        )
        self._carriers = np.empty(2 * SAMPLES_PER_BLOCK, np.float32)
        self._carriers[0::2] = carriers.real * 32768
        self._carriers[1::2] = carriers.imag * 32768

        # Drawing fresh noise for every block would cost most of a core on small machines.
        deviation = np.sqrt(10 ** (NOISE_DBFS / 10) / 2) * 32768
        self._noise = self._random.normal(0, deviation, 2 * _NOISE_SAMPLES).astype(np.float32)
        self._next_block_s = 0.0

    def open(self) -> None:
        self._next_block_s = time.monotonic()

    def read_block(self) -> IqBlock:
        self._next_block_s += SAMPLES_PER_BLOCK / SAMPLE_RATE_HZ
        delay_s = self._next_block_s - time.monotonic()
        if delay_s > 0:
            time.sleep(delay_s)
        elif delay_s < -_MAX_DELAY_S:
            # The computer slept: carry on from now instead of replaying the past.
            self._next_block_s = time.monotonic()

        start = self._random.integers(len(self._noise) - 2 * SAMPLES_PER_BLOCK)
        signal = self._carriers + self._noise[start : start + 2 * SAMPLES_PER_BLOCK]
        return IqBlock(
            samples=np.clip(np.round(signal), -32768, 32767).astype("<i2"),
            sample_format="ci16_le",
            center_frequency_hz=CENTER_FREQUENCY_HZ,
            sample_rate_hz=SAMPLE_RATE_HZ,
            gain_db=GAIN_DB,
            lost_samples=0,
        )

    def close(self) -> None:
        pass

"""Saturation of the receiver, measured on raw samples (AD-5)."""

from collections import deque

import numpy as np

from .iq import IqBlock

SATURATED_SHARE = 0.01
WINDOW_S = 1.0

# Lowest and highest raw values: a sample that reaches one of them may have been clipped.
_STOPS = {"cu8": (0, 255), "ci16_le": (-32768, 32767), "cf32_le": (-1.0, 1.0)}


def count_clipped(block: IqBlock) -> int:
    """Return how many samples have their I or their Q at a stop."""
    low, high = _STOPS[block.sample_format]
    clipped = (block.samples <= low) | (block.samples >= high)
    return int(np.count_nonzero(clipped[0::2] | clipped[1::2]))


class SaturationMeter:
    """Tell whether the signal of the last second saturates, with the current settings."""

    def __init__(self) -> None:
        self._settings: tuple[int, float] | None = None
        self._blocks: deque[tuple[int, int]] = deque()  # clipped samples, samples
        self._clipped = 0
        self._samples = 0

    def add(self, block: IqBlock) -> bool:
        settings = (block.center_frequency_hz, block.gain_db)
        if settings != self._settings:
            self._settings = settings
            self._blocks.clear()
            self._clipped = self._samples = 0
        self._blocks.append((count_clipped(block), block.sample_count))
        self._clipped += self._blocks[-1][0]
        self._samples += block.sample_count
        while self._samples - self._blocks[0][1] >= WINDOW_S * block.sample_rate_hz:
            clipped, samples = self._blocks.popleft()
            self._clipped -= clipped
            self._samples -= samples
        return self._clipped >= SATURATED_SHARE * self._samples

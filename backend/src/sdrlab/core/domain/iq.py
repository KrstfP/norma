"""IQ samples as a source delivers them."""

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class IqBlock:
    """Contiguous samples taken with one set of receiver settings."""

    samples: np.ndarray  # interleaved I, Q in the native sample format
    sample_format: str  # "cu8", "ci16_le" or "cf32_le" (SigMF names)
    center_frequency_hz: int
    sample_rate_hz: int
    gain_db: float
    lost_samples: int  # samples lost just before this block
    restarted: bool = False  # does not follow the previous block, without any loss

    @property
    def sample_count(self) -> int:
        return len(self.samples) // 2


def to_complex(samples: np.ndarray, sample_format: str) -> np.ndarray:
    """Convert interleaved native samples to complex values, where 1.0 is full scale."""
    match sample_format:
        case "cu8":
            values = (samples.astype(np.float32) - 127.5) / 127.5
        case "ci16_le":
            values = samples.astype(np.float32) / 32768
        case "cf32_le":
            values = samples.astype(np.float32)
        case _:
            raise ValueError(f"unknown sample format: {sample_format}")
    return values[0::2] + 1j * values[1::2]

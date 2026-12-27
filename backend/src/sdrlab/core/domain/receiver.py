"""What can be set on a receiver."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ReceiverSettings:
    center_frequency_hz: int
    gain_db: float


@dataclass(frozen=True)
class ReceiverLimits:
    """What a source accepts. Nothing else may assume a model of receiver (AD-3)."""

    min_center_frequency_hz: int
    max_center_frequency_hz: int
    gains_db: tuple[float, ...]  # ascending

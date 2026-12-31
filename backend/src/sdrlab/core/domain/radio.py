"""What the application does with the signal, and the FM station that it plays."""

from dataclasses import dataclass
from enum import StrEnum

MIN_STATION_HZ = 87_500_000
MAX_STATION_HZ = 108_000_000
FIRST_STATION_HZ = 100_000_000


class Mode(StrEnum):
    """One at a time, for every page (AD-16)."""

    SPECTRUM = "spectrum"
    FM_RADIO = "fm_radio"


@dataclass(frozen=True)
class RadioState:
    station_hz: int
    stereo: bool = False
    name: str | None = None  # sent by the station (RDS), like its text
    text: str | None = None

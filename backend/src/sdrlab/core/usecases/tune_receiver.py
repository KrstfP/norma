"""Change the band and the gain of the receiver."""

import threading
from collections.abc import Callable

from ..domain import ReceiverSettings
from ..ports import IqSource, SourceUnavailable


class FrequencyOutOfRange(ValueError):
    """The source cannot be centred on this frequency."""


class GainNotSupported(ValueError):
    """The source does not have this gain."""


class ReceiverTuner:
    """Can be called from any thread: commands apply one after the other."""

    def __init__(self, source: IqSource, is_available: Callable[[], bool]) -> None:
        self._source = source
        self._is_available = is_available
        self._lock = threading.Lock()

    def tune(
        self, center_frequency_hz: int | None = None, gain_db: float | None = None
    ) -> ReceiverSettings:
        """Apply the given settings, all or none. Return the settings asked of the source."""
        with self._lock:
            if not self._is_available():
                raise SourceUnavailable
            limits = self._source.limits
            current = self._source.settings
            if center_frequency_hz is None:
                center_frequency_hz = current.center_frequency_hz
            elif not (
                limits.min_center_frequency_hz
                <= center_frequency_hz
                <= limits.max_center_frequency_hz
            ):
                raise FrequencyOutOfRange(center_frequency_hz)
            if gain_db is None:
                gain_db = current.gain_db
            elif gain_db not in limits.gains_db:
                raise GainNotSupported(gain_db)
            settings = ReceiverSettings(center_frequency_hz, gain_db)
            self._source.apply(settings)
            return settings

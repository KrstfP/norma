"""Change the mode, the station, the band and the gain of the receiver."""

import threading
from collections.abc import Callable

from ..domain import Mode, ReceiverSettings
from ..domain.fm import can_play_fm, fm_center_frequency
from ..domain.radio import FIRST_STATION_HZ, MAX_STATION_HZ, MIN_STATION_HZ
from ..ports import IqSource, SourceUnavailable
from .play_radio import RadioPlayer


class FrequencyOutOfRange(ValueError):
    """The source cannot be centred on this frequency."""


class GainNotSupported(ValueError):
    """The source does not have this gain."""


class WrongMode(Exception):
    """The active mode does not take this command."""

    def __init__(self, active: Mode) -> None:
        super().__init__(active)
        self.active = active


class SampleRateNotSupported(Exception):
    """The radio cannot use the sample rate of the source."""


class StationOutOfRange(ValueError):
    """This frequency is not in the FM band."""


class ReceiverTuner:
    """Can be called from any thread: commands apply one after the other.

    A refused command changes nothing.
    """

    def __init__(
        self, source: IqSource, is_available: Callable[[], bool], radio: RadioPlayer
    ) -> None:
        self._source = source
        self._is_available = is_available
        self._radio = radio
        self._mode = Mode.SPECTRUM
        self._station_hz = FIRST_STATION_HZ
        self._lock = threading.Lock()

    def tune(
        self, center_frequency_hz: int | None = None, gain_db: float | None = None
    ) -> ReceiverSettings:
        """Apply the given settings, all or none. Return the settings asked of the source."""
        with self._lock:
            if self._mode is Mode.FM_RADIO and center_frequency_hz is not None:
                raise WrongMode(self._mode)
            return self._apply(center_frequency_hz, gain_db)

    def _apply(
        self, center_frequency_hz: int | None = None, gain_db: float | None = None
    ) -> ReceiverSettings:
        self._check_available()
        limits = self._source.limits
        current = self._source.settings
        if center_frequency_hz is None:
            center_frequency_hz = current.center_frequency_hz
        elif not (
            limits.min_center_frequency_hz <= center_frequency_hz <= limits.max_center_frequency_hz
        ):
            raise FrequencyOutOfRange(center_frequency_hz)
        if gain_db is None:
            gain_db = current.gain_db
        elif gain_db not in limits.gains_db:
            raise GainNotSupported(gain_db)
        settings = ReceiverSettings(center_frequency_hz, gain_db)
        self._source.apply(settings)
        return settings

    def _check_available(self) -> None:
        if not self._is_available():
            raise SourceUnavailable

    def change_mode(self, mode: Mode) -> None:
        """Leaving the radio keeps its band. Coming back to it plays its last station."""
        with self._lock:
            if mode is self._mode:
                return
            if mode is Mode.FM_RADIO:
                self._check_available()
                self._play(self._station_hz)
            else:
                self._radio.play(None)
            self._mode = mode

    def choose_station(self, station_hz: int) -> None:
        with self._lock:
            if self._mode is not Mode.FM_RADIO:
                raise WrongMode(self._mode)
            if not MIN_STATION_HZ <= station_hz <= MAX_STATION_HZ:
                raise StationOutOfRange(station_hz)
            self._check_available()
            if station_hz != self._station_hz:  # the same one goes on without a cut
                self._play(station_hz)
                self._station_hz = station_hz

    def _play(self, station_hz: int) -> None:
        sample_rate_hz = self._radio.sample_rate_hz
        if sample_rate_hz is None:
            raise SourceUnavailable
        if not can_play_fm(sample_rate_hz):
            raise SampleRateNotSupported
        active_hz = self._source.settings.center_frequency_hz
        center_hz = fm_center_frequency(station_hz, active_hz, sample_rate_hz)
        if center_hz != active_hz:
            self._apply(center_hz)
        self._radio.play(station_hz)

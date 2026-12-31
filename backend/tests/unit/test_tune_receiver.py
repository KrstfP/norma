import pytest

from sdrlab.core.domain import Mode, ReceiverLimits, ReceiverSettings
from sdrlab.core.ports import SettingRefused, SourceUnavailable
from sdrlab.core.usecases.tune_receiver import (
    FrequencyOutOfRange,
    GainNotSupported,
    ReceiverTuner,
    WrongMode,
)


class Source:
    limits = ReceiverLimits(1000, 2000, (0.0, 9.0, 19.7))

    def __init__(self) -> None:
        self.settings = ReceiverSettings(1500, 9.0)
        self.applied: list[ReceiverSettings] = []

    def apply(self, settings: ReceiverSettings) -> None:
        self.settings = settings
        self.applied.append(settings)


class Radio:
    """Remembers what it was asked to play."""

    def __init__(self, sample_rate_hz: int | None = 2_400_000) -> None:
        self.sample_rate_hz = sample_rate_hz
        self.played: list[int | None] = []

    def play(self, station_hz: int | None) -> None:
        self.played.append(station_hz)


class FmSource(Source):
    limits = ReceiverLimits(24_000_000, 1_766_000_000, (0.0, 9.0))

    def __init__(self) -> None:
        super().__init__()
        self.settings = ReceiverSettings(100_000_000, 9.0)


def test_a_missing_setting_keeps_its_value() -> None:
    source = Source()
    tuner = ReceiverTuner(source, lambda: True, Radio())
    assert tuner.tune(center_frequency_hz=1000) == ReceiverSettings(1000, 9.0)
    assert tuner.tune(gain_db=0.0) == ReceiverSettings(1000, 0.0)
    assert tuner.tune(2000, 19.7) == ReceiverSettings(2000, 19.7)
    assert len(source.applied) == 3


@pytest.mark.parametrize(
    ("command", "error"),
    [
        ({"center_frequency_hz": 999, "gain_db": 0.0}, FrequencyOutOfRange),
        ({"center_frequency_hz": 2001}, FrequencyOutOfRange),
        ({"center_frequency_hz": 1200, "gain_db": 10.0}, GainNotSupported),
    ],
)
def test_a_refused_command_applies_nothing(command: dict, error: type[Exception]) -> None:
    source = Source()
    with pytest.raises(error):
        ReceiverTuner(source, lambda: True, Radio()).tune(**command)
    assert source.applied == []


def test_a_source_that_does_not_work_takes_no_command() -> None:
    # Before its first opening, a source has neither limits nor settings.
    with pytest.raises(SourceUnavailable):
        ReceiverTuner(object(), lambda: False, Radio()).tune(gain_db=0.0)


def test_the_radio_plays_the_last_station_and_the_same_one_without_a_cut() -> None:
    source, radio = FmSource(), Radio()
    tuner = ReceiverTuner(source, lambda: True, radio)
    tuner.change_mode(Mode.FM_RADIO)
    tuner.change_mode(Mode.FM_RADIO)
    tuner.choose_station(105_500_000)
    tuner.choose_station(105_500_000)
    tuner.change_mode(Mode.SPECTRUM)
    tuner.change_mode(Mode.FM_RADIO)
    assert radio.played == [100_000_000, 105_500_000, None, 105_500_000]
    assert [s.center_frequency_hz for s in source.applied] == [99_700_000, 105_200_000]


def test_a_refused_band_keeps_the_mode_and_the_station() -> None:
    source, radio = FmSource(), Radio()
    tuner = ReceiverTuner(source, lambda: True, radio)

    def refuse(_settings: ReceiverSettings) -> None:
        raise SettingRefused("no")

    accept, source.apply = source.apply, refuse
    with pytest.raises(SettingRefused):
        tuner.change_mode(Mode.FM_RADIO)
    with pytest.raises(WrongMode):
        tuner.choose_station(105_500_000)
    source.apply = accept
    tuner.change_mode(Mode.FM_RADIO)
    source.apply = refuse
    with pytest.raises(SettingRefused):
        tuner.choose_station(105_500_000)
    assert radio.played == [100_000_000]


def test_the_radio_waits_for_the_first_samples() -> None:
    with pytest.raises(SourceUnavailable):
        ReceiverTuner(FmSource(), lambda: True, Radio(None)).change_mode(Mode.FM_RADIO)

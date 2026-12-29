import pytest

from sdrlab.core.domain import ReceiverLimits, ReceiverSettings
from sdrlab.core.ports import SourceUnavailable
from sdrlab.core.usecases.tune_receiver import FrequencyOutOfRange, GainNotSupported, ReceiverTuner


class Source:
    limits = ReceiverLimits(1000, 2000, (0.0, 9.0, 19.7))

    def __init__(self) -> None:
        self.settings = ReceiverSettings(1500, 9.0)
        self.applied: list[ReceiverSettings] = []

    def apply(self, settings: ReceiverSettings) -> None:
        self.settings = settings
        self.applied.append(settings)


def test_a_missing_setting_keeps_its_value() -> None:
    source = Source()
    tuner = ReceiverTuner(source, lambda: True)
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
        ReceiverTuner(source, lambda: True).tune(**command)
    assert source.applied == []


def test_a_source_that_does_not_work_takes_no_command() -> None:
    # Before its first opening, a source has neither limits nor settings.
    with pytest.raises(SourceUnavailable):
        ReceiverTuner(object(), lambda: False).tune(gain_db=0.0)

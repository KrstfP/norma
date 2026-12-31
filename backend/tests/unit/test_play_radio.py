import numpy as np
import pytest

from sdrlab.core.domain import IqBlock, RadioState
from sdrlab.core.domain.fm import FmReceiver
from sdrlab.core.usecases.play_radio import RadioPlayer

STATION_HZ = 100_300_000


def block(center_hz: int = 100_000_000, lost: int = 0, count: int = 240_000) -> IqBlock:
    """0.1 s of silence, by default."""
    return IqBlock(np.zeros(2 * count, "<i2"), "ci16_le", center_hz, 2_400_000, 28.0, lost)


class Radio(RadioPlayer):
    def __init__(self) -> None:
        self.states: list[RadioState | None] = []
        self.events: list[object] = []  # packet numbers and "drop", in order
        super().__init__(
            self.states.append,
            lambda number, _samples: self.events.append(number),
            lambda: self.events.append("drop"),
        )

    def packets(self) -> list[object]:
        return [event for event in self.events if event != "drop"]


def test_silent_until_a_station_is_chosen_but_the_rate_is_known() -> None:
    radio = Radio()
    assert radio.sample_rate_hz is None
    radio.add(0, block())
    assert radio.sample_rate_hz == 2_400_000
    assert not radio.events
    radio.play(STATION_HZ)
    for _ in range(5):
        radio.add(0, block())
    assert radio.states == [RadioState(STATION_HZ, False)]
    assert radio.packets() == list(range(len(radio.packets()))) != []
    radio.play(None)
    heard = len(radio.events)
    radio.add(0, block())
    assert radio.states[-1] is None
    assert len(radio.events) == heard


def test_a_block_of_another_band_is_silent() -> None:
    radio = Radio()
    radio.play(STATION_HZ)
    for _ in range(5):
        radio.add(0, block(center_hz=90_000_000))
    assert not radio.packets()


def test_the_blocks_from_before_a_failure_are_ignored() -> None:
    radio = Radio()
    radio.play(STATION_HZ)
    radio.interrupt(1)
    for _ in range(5):
        radio.add(0, block())
    assert not radio.packets()
    for _ in range(5):
        radio.add(1, block())
    assert radio.packets()


def test_no_older_sound_comes_after_a_change_of_station() -> None:
    radio = Radio()
    radio.play(STATION_HZ)

    class Turning(np.ndarray):
        """Changes the station while the block is being computed."""

        def astype(self, *args: object, **kwargs: object) -> np.ndarray:
            radio.play(STATION_HZ + 100_000)
            return np.asarray(self).astype(*args, **kwargs)

    long = block(count=1_200_000)
    turning = IqBlock(long.samples.view(Turning), *list(vars(long).values())[1:])
    radio.events.clear()
    radio.add(0, turning)
    assert radio.events == ["drop"]


def test_the_name_goes_with_its_station(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(FmReceiver, "name", "SDR LAB")
    monkeypatch.setattr(FmReceiver, "text", "Bonjour")
    received = RadioState(STATION_HZ, False, "SDR LAB", "Bonjour")
    radio = Radio()
    radio.play(STATION_HZ)
    radio.add(0, block())
    assert radio.states[-1] == received
    radio.play(STATION_HZ + 100_000)
    assert radio.states[-1] == RadioState(STATION_HZ + 100_000, False, None, None)
    radio.play(STATION_HZ)
    radio.add(0, block())
    assert radio.states[-1] == received
    radio.interrupt(1)
    assert radio.states[-1] == RadioState(STATION_HZ, False, None, None)

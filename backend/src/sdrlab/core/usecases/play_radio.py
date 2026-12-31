"""Play an FM station from the blocks of the source."""

import threading
from collections.abc import Callable

import numpy as np

from ..domain import IqBlock, RadioState
from ..domain.fm import FmReceiver, is_station_received
from ..domain.iq import to_complex


class RadioPlayer:
    """Silent until `play`. Can be called from any thread.

    `publish_state` gets the state of the radio, None when it is off. `publish_sound` gets each
    packet with its number. `drop_sound` is called when the sound published so far is over: no
    older sound is published after it.
    """

    def __init__(
        self,
        publish_state: Callable[[RadioState | None], None],
        publish_sound: Callable[[int, np.ndarray], None],
        drop_sound: Callable[[], None],
    ) -> None:
        self.sample_rate_hz: int | None = None  # until the first block
        self._publish_state = publish_state
        self._publish_sound = publish_sound
        self._drop_sound = drop_sound
        self._lock = threading.Lock()
        self._state: RadioState | None = None
        self._reception = 0
        self._next_number = 0
        # Used by the computing thread alone, except that a new sound takes them away.
        self._receiver: FmReceiver | None = None
        self._band: tuple[int, int] | None = None

    def play(self, station_hz: int | None) -> None:
        """Play this station, or nothing for None."""
        with self._lock:
            self._start_again(None if station_hz is None else RadioState(station_hz))

    def interrupt(self, reception: int) -> None:
        """The source fails: ignore the blocks of the receptions before this one."""
        with self._lock:
            self._reception = reception
            self._start_again(self._state and RadioState(self._state.station_hz))

    def _start_again(self, state: RadioState | None) -> None:
        self._receiver = None
        self._drop_sound()
        self._set_state(state)

    def _set_state(self, state: RadioState | None) -> None:
        if state != self._state:
            self._state = state
            self._publish_state(state)

    def add(self, reception: int, block: IqBlock) -> None:
        """Called from the computing thread, for each block of the source."""
        self.sample_rate_hz = block.sample_rate_hz
        with self._lock:
            state = self._state
            if state is None or reception != self._reception:
                return
            receiver = self._receiver_for(state.station_hz, block)
        if receiver is None:
            return
        # Without the lock, because it takes time: a command never waits for a computation.
        packets = receiver.add(to_complex(block.samples, block.sample_format))
        with self._lock:
            if receiver is not self._receiver:
                return  # the station changed or the source failed in the meantime
            self._set_state(
                RadioState(state.station_hz, receiver.stereo, receiver.name, receiver.text)
            )
            for packet in packets:
                self._publish_sound(self._next_number, packet)
                self._next_number += 1

    def _receiver_for(self, station_hz: int, block: IqBlock) -> FmReceiver | None:
        band = (block.center_frequency_hz, block.sample_rate_hz)
        if not is_station_received(station_hz, *band):
            return None  # the source has not moved to its band yet
        if self._receiver is None or band != self._band:
            self._band = band
            self._receiver = FmReceiver(
                block.sample_rate_hz, station_hz - block.center_frequency_hz
            )
        elif block.lost_samples or block.restarted:
            self._receiver.restart()
        return self._receiver

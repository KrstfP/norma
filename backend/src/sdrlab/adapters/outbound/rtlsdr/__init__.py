"""RTL-SDR dongle as an IQ source."""

import queue
import threading
import time
from collections.abc import Callable

import numpy as np

from ....core.domain import IqBlock, ReceiverLimits, ReceiverSettings
from ....core.ports import SettingRefused
from .clock import StreamClock
from .dongle import Dongle, RtlSdrDongle

START_FREQUENCY_HZ = 100_000_000
SAMPLES_PER_BLOCK = 65_536
QUEUE_BLOCKS = 32
STALL_S = 5.0
_STALL_CHECK_S = 0.5
# After a change of settings, for the tuner to settle and the blocks to arrive.
SETTLING_S = 0.02
_CLOSE_LIMIT_S = 2.0


class RtlSdrSource:
    """The dongle is opened by `open`, which also fills `limits` and `settings`.

    The driver delivers from its own thread. Blocks taken while the settings change are dropped,
    even when they arrive late: their place in the stream tells when they were taken.
    """

    kind = "rtlsdr"
    limits: ReceiverLimits
    settings: ReceiverSettings

    def __init__(
        self,
        sample_rate_hz: int,
        open_dongle: Callable[[int], Dongle] = RtlSdrDongle,
        monotonic: Callable[[], float] = time.monotonic,
    ) -> None:
        self._wanted_rate_hz = sample_rate_hz
        self._open_dongle = open_dongle
        self._monotonic = monotonic
        # Bounded by hand, so that a failure always gets in.
        self._blocks: queue.SimpleQueue[IqBlock | OSError] = queue.SimpleQueue()
        self._reader = threading.Thread(target=self._read, name="rtlsdr", daemon=True)
        self._lock = threading.Lock()  # protects what follows, never held during a USB transfer
        self._changing = False
        self._clean_from = 0.0  # position of the first sample with the current settings
        self._restarted = False  # samples were dropped since the last block
        self._lost = 0  # not reported yet
        self._last_arrival_s = 0.0

    def open(self) -> None:
        self._dongle = self._open_dongle(self._wanted_rate_hz)
        self.limits = self._dongle.limits
        self._clock = StreamClock(self._dongle.sample_rate_hz)
        self.settings = ReceiverSettings(
            self._dongle.set_center_frequency(START_FREQUENCY_HZ),
            self._dongle.set_gain(self.limits.gains_db[0]),
        )
        self._last_arrival_s = self._monotonic()
        self._reader.start()

    def apply(self, settings: ReceiverSettings) -> None:
        """Raise SettingRefused, with the message of the driver, when the former settings stay."""
        former = active = self.settings
        if settings == former:
            return
        with self._lock:
            self._changing = True
        try:
            if settings.center_frequency_hz != former.center_frequency_hz:
                frequency_hz = self._dongle.set_center_frequency(settings.center_frequency_hz)
                active = ReceiverSettings(frequency_hz, active.gain_db)
            if settings.gain_db != former.gain_db:
                gain_db = self._dongle.set_gain(settings.gain_db)
                active = ReceiverSettings(active.center_frequency_hz, gain_db)
        except OSError as refusal:
            active = former
            self._restore(former)
            raise SettingRefused(str(refusal)) from refusal
        finally:
            with self._lock:
                self.settings = active
                self._clean_from = self._position_after_settling()
                self._changing = False

    def _position_after_settling(self) -> float:
        if not self._clock.position:
            return 2 * SAMPLES_PER_BLOCK  # the first block, still on its way, is not over
        return self._clock.position_at(self._monotonic() + SETTLING_S)

    def _restore(self, settings: ReceiverSettings) -> None:
        # A refused setting leaves the tuner in an unknown state.
        try:
            self._dongle.set_center_frequency(settings.center_frequency_hz)
            self._dongle.set_gain(settings.gain_db)
        except OSError as failure:
            self._blocks.put(failure)  # nothing is known about the next samples: stop

    def read_block(self) -> IqBlock:
        while True:
            try:
                block = self._blocks.get(timeout=_STALL_CHECK_S)
                break
            except queue.Empty:
                # Many changes in a row drop every block of a dongle that works.
                if self._monotonic() - self._last_arrival_s > STALL_S:
                    raise TimeoutError(f"the RTL-SDR sent nothing for {STALL_S:g} s") from None
        if isinstance(block, OSError):
            raise block
        return block

    def close(self) -> None:
        deadline_s = time.monotonic() + _CLOSE_LIMIT_S
        # Repeated, because the reading may be about to start.
        while self._reader.is_alive() and time.monotonic() < deadline_s:
            self._dongle.cancel()
            self._reader.join(timeout=0.1)
        if not self._reader.is_alive():
            self._dongle.close()  # it would wait for ever during a reading

    def _read(self) -> None:
        failure = OSError("the RTL-SDR stopped sending samples")
        try:
            self._dongle.read(self._receive, 2 * SAMPLES_PER_BLOCK)
        except OSError as error:
            failure = error
        self._blocks.put(failure)

    def _receive(self, data: bytes) -> None:
        now_s = self._monotonic()
        count = len(data) // 2
        with self._lock:
            self._last_arrival_s = now_s
            self._lost += self._clock.add(count, now_s)
            if self._changing or self._clock.position - count < self._clean_from:
                self._restarted = True
                return
            if self._blocks.qsize() >= QUEUE_BLOCKS:
                self._lost += count
                return
            block = IqBlock(
                samples=np.frombuffer(data, np.uint8).copy(),  # the driver reuses its buffer
                sample_format="cu8",
                center_frequency_hz=self.settings.center_frequency_hz,
                sample_rate_hz=self._dongle.sample_rate_hz,
                gain_db=self.settings.gain_db,
                lost_samples=self._lost,
                restarted=self._restarted,
            )
            self._lost = 0
            self._restarted = False
            self._blocks.put(block)


__all__ = ["Dongle", "RtlSdrSource"]

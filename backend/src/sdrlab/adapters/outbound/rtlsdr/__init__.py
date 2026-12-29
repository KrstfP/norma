"""RTL-SDR dongle as an IQ source."""

import queue
import threading
import time
from collections.abc import Callable

import numpy as np

from ....core.domain import IqBlock, ReceiverLimits, ReceiverSettings
from ....core.ports import SettingRefused, SourceUnavailable
from .clock import StreamClock
from .dongle import Dongle, RtlSdrDongle

START_FREQUENCY_HZ = 100_000_000
SAMPLES_PER_BLOCK = 65_536
QUEUE_BLOCKS = 32
STALL_S = 3.0  # the failure must show within 5 s
_STALL_CHECK_S = 0.5
# After a change of settings, for the tuner to settle and the blocks to arrive.
SETTLING_S = 0.02
_CLOSE_LIMIT_S = 2.0


class RtlSdrSource:
    """The dongle is opened by `open`, which also fills `limits` and `settings`.

    It can be opened again after `close`, even on another dongle: the last settings come back.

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
        self._dongle: Dongle | None = None
        self._usage = threading.Lock()  # the dongle is never closed while a setting uses it
        self._lock = threading.Lock()  # protects what follows, never held during a USB transfer
        self._lost = 0  # not reported yet

    def open(self) -> None:
        with self._usage:
            self._close()
            if self._dongle:
                raise _silence()  # its reading never ended: nothing else can use it
            dongle = self._open_dongle(self._wanted_rate_hz)
            try:
                wanted = self._wanted_settings(dongle.limits)
                settings = ReceiverSettings(
                    dongle.set_center_frequency(wanted.center_frequency_hz),
                    dongle.set_gain(wanted.gain_db),
                )
            except BaseException:
                dongle.cancel()
                dongle.close()
                raise
            self._dongle = dongle
            self.limits = dongle.limits
            self.settings = settings
            self._clock = StreamClock(dongle.sample_rate_hz)
            # Bounded by hand, so that a failure always gets in.
            self._blocks: queue.SimpleQueue[IqBlock | OSError] = queue.SimpleQueue()
            self._changing = False
            # Position of the first sample with the current settings, sent just before the reading.
            self._clean_from = SETTLING_S * dongle.sample_rate_hz
            self._restarted = False  # samples were dropped since the last block
            self._last_arrival_s = self._monotonic()
            self._reader = threading.Thread(
                target=self._read, args=(dongle,), name="rtlsdr", daemon=True
            )
            self._reader.start()

    def _wanted_settings(self, limits: ReceiverLimits) -> ReceiverSettings:
        """Return the last settings, or the closest ones that this dongle accepts."""
        last = getattr(self, "settings", None)
        if last is None:
            return ReceiverSettings(START_FREQUENCY_HZ, limits.gains_db[0])
        low, high = limits.min_center_frequency_hz, limits.max_center_frequency_hz
        return ReceiverSettings(
            min(max(last.center_frequency_hz, low), high),
            min(limits.gains_db, key=lambda gain_db: abs(gain_db - last.gain_db)),
        )

    def apply(self, settings: ReceiverSettings) -> None:
        """Raise SettingRefused, with the message of the driver, when the former settings stay."""
        with self._usage:
            if not self._dongle:
                raise SourceUnavailable
            self._apply(settings)

    def _apply(self, settings: ReceiverSettings) -> None:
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
            self._blocks.put(failure)  # nothing is known about the next samples: start again

    def read_block(self) -> IqBlock:
        while True:
            try:
                block = self._blocks.get(timeout=_STALL_CHECK_S)
                break
            except queue.Empty:
                # Many changes in a row drop every block of a dongle that works.
                if self._monotonic() - self._last_arrival_s > STALL_S:
                    raise _silence() from None
        if isinstance(block, OSError):
            raise block
        return block

    def close(self) -> None:
        with self._usage:
            self._close()

    def _close(self) -> None:
        if not self._dongle:
            return
        deadline_s = time.monotonic() + _CLOSE_LIMIT_S
        self._dongle.cancel()
        # Repeated, because the reading may be about to start.
        while self._reader.is_alive() and time.monotonic() < deadline_s:
            self._dongle.cancel()
            self._reader.join(timeout=0.1)
        if not self._reader.is_alive():
            self._dongle.close()  # it would wait for ever during a reading
            self._dongle = None

    def _read(self, dongle: Dongle) -> None:
        failure = OSError("the RTL-SDR stopped sending samples")
        try:
            dongle.read(self._receive, 2 * SAMPLES_PER_BLOCK)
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
                sample_rate_hz=self._clock.rate,
                gain_db=self.settings.gain_db,
                lost_samples=self._lost,
                restarted=self._restarted,
            )
            self._lost = 0
            self._restarted = False
            self._blocks.put(block)


def _silence() -> TimeoutError:
    return TimeoutError(f"the RTL-SDR sent nothing for {STALL_S:g} s")


__all__ = ["Dongle", "RtlSdrSource"]

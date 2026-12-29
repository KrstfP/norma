"""The RTL-SDR source, on a dongle and a clock that the tests drive."""

import sys
import threading
import time
from types import SimpleNamespace

import numpy as np
import pytest

from sdrlab.adapters.outbound.rtlsdr import QUEUE_BLOCKS, SAMPLES_PER_BLOCK, RtlSdrSource
from sdrlab.adapters.outbound.rtlsdr.clock import StreamClock
from sdrlab.adapters.outbound.rtlsdr.dongle import RtlSdrDongle
from sdrlab.core.domain import ReceiverLimits, ReceiverSettings
from sdrlab.core.ports import SettingRefused, SourceAbsent, SourceUnavailable

RATE = 2_400_000
BLOCK_S = SAMPLES_PER_BLOCK / RATE


class FakeDongle:
    limits = ReceiverLimits(24_000_000, 1_766_000_000, (0.0, 0.9, 1.4, 49.6))

    def __init__(self, sample_rate_hz: int) -> None:
        self.sample_rate_hz = sample_rate_hz
        self.calls: list[tuple[str, float]] = []
        self.failures: list[OSError | None] = []  # for the next calls
        self.closed = False
        self._cancelled = threading.Event()
        self.end: OSError | None = None

    def _set(self, name: str, value: float) -> float:
        self.calls.append((name, value))
        if self.failures and (failure := self.failures.pop(0)):
            raise failure
        return value

    def set_center_frequency(self, frequency_hz: int) -> int:
        return self._set("frequency", frequency_hz)

    def set_gain(self, gain_db: float) -> float:
        return self._set("gain", gain_db)

    def read(self, on_samples, size: int) -> None:
        self._cancelled.wait()
        if self.end:
            raise self.end

    def cancel(self) -> None:
        self._cancelled.set()

    def close(self) -> None:
        self.closed = True


class Bench:
    """Deliver blocks at chosen times. Block `n` is filled with the value `n`."""

    def __init__(self) -> None:
        self.now_s = 1000.0
        self.dongle: FakeDongle | None = None
        self.dongles: list[FakeDongle] = []
        self.refusals: list[OSError | None] = []  # for the next openings
        self.opening_failures: list[OSError | None] = []  # for the settings of the next dongle
        self.limits = FakeDongle.limits
        self.source = RtlSdrSource(RATE, self._open, lambda: self.now_s)
        self.source.open()
        self.sent = 0
        self.send()  # taken while the tuner settles
        self.sent = 0

    def _open(self, sample_rate_hz: int) -> FakeDongle:
        if self.refusals and (refusal := self.refusals.pop(0)):
            raise refusal
        self.dongle = FakeDongle(sample_rate_hz)
        self.dongle.limits = self.limits
        self.dongle.failures, self.opening_failures = self.opening_failures, []
        self.dongles.append(self.dongle)
        return self.dongle

    def send(self, blocks: int = 1, *, late: bool = False) -> None:
        for _ in range(blocks):
            if not late:
                self.now_s += BLOCK_S
            self.source._receive(bytes([self.sent % 256]) * (2 * SAMPLES_PER_BLOCK))
            self.sent += 1

    def received(self) -> list:
        return [self.source.read_block() for _ in range(self.source._blocks.qsize())]


@pytest.fixture
def bench():
    bench = Bench()
    yield bench
    bench.source.close()


def test_it_starts_at_100_mhz_with_the_lowest_gain(bench) -> None:
    assert bench.source.settings == ReceiverSettings(100_000_000, 0.0)
    assert bench.dongle.calls == [("frequency", 100_000_000), ("gain", 0.0)]
    bench.send()
    [block] = bench.received()
    assert (block.sample_format, block.sample_count, block.sample_rate_hz) == (
        "cu8",
        SAMPLES_PER_BLOCK,
        RATE,
    )
    assert (block.center_frequency_hz, block.gain_db, block.lost_samples) == (100_000_000, 0.0, 0)


def test_the_samples_taken_while_the_tuner_settles_after_an_opening_are_dropped(bench) -> None:
    for _ in range(2):
        bench.source.close()
        bench.source.open()
        first = bench.sent
        bench.send(3)
        assert [int(block.samples[0]) for block in bench.received()] == [first + 1, first + 2]


def test_only_the_changed_setting_is_sent(bench) -> None:
    bench.dongle.calls.clear()
    bench.source.apply(ReceiverSettings(100_000_000, 0.9))
    bench.source.apply(ReceiverSettings(101_300_000, 0.9))
    bench.source.apply(ReceiverSettings(101_300_000, 0.9))
    assert bench.dongle.calls == [("gain", 0.9), ("frequency", 101_300_000)]


def test_samples_taken_before_a_change_are_dropped_even_when_they_come_late(bench) -> None:
    bench.send(10)
    bench.received()
    # The computer is busy: 5 blocks wait in the driver while the band changes.
    bench.now_s += 5 * BLOCK_S
    bench.source.apply(ReceiverSettings(101_300_000, 0.0))
    bench.send(5, late=True)
    assert bench.received() == []
    bench.send(100)
    blocks = bench.received()
    # Block 15 was being filled when the tuner settled.
    assert [int(block.samples[0]) for block in blocks[:2]] == [16, 17]
    assert {block.center_frequency_hz for block in blocks} == {101_300_000}
    assert sum(block.lost_samples for block in blocks) == 0


def test_a_block_that_arrives_during_a_change_is_dropped(bench) -> None:
    bench.send(3)
    bench.received()

    def deliver_meanwhile(gain_db: float) -> float:
        bench.send()
        return gain_db

    bench.dongle.set_gain = deliver_meanwhile
    bench.source.apply(ReceiverSettings(100_000_000, 49.6))
    assert bench.received() == []


def test_a_refused_setting_restores_the_former_ones(bench) -> None:
    bench.dongle.calls.clear()
    bench.dongle.failures = [None, OSError("Pipe error")]
    with pytest.raises(SettingRefused, match=r"^Pipe error$"):
        bench.source.apply(ReceiverSettings(101_300_000, 1.4))
    assert bench.dongle.calls[-2:] == [("frequency", 100_000_000), ("gain", 0.0)]
    assert bench.source.settings == ReceiverSettings(100_000_000, 0.0)
    bench.send(5)
    blocks = bench.received()
    assert {block.center_frequency_hz for block in blocks} == {100_000_000}
    # Same settings, but samples are missing: no FFT may span the hole.
    assert [block.restarted for block in blocks] == [True] + [False] * (len(blocks) - 1)


def test_settings_that_cannot_be_restored_stop_the_source(bench) -> None:
    bench.dongle.failures = [OSError("refused"), OSError("No such device")]
    with pytest.raises(SettingRefused, match="refused"):
        bench.source.apply(ReceiverSettings(101_300_000, 0.0))
    with pytest.raises(OSError, match="No such device"):
        bench.source.read_block()


def test_asking_for_the_active_settings_drops_nothing(bench) -> None:
    bench.send()
    bench.source.apply(ReceiverSettings(100_000_000, 0.0))
    bench.send()
    assert [block.restarted for block in bench.received()] == [True, False]


def test_only_a_silent_dongle_is_a_failure(bench, monkeypatch) -> None:
    monkeypatch.setattr("sdrlab.adapters.outbound.rtlsdr._STALL_CHECK_S", 0.01)
    found = []
    reader = threading.Thread(target=lambda: found.append(bench.source.read_block()))
    reader.start()
    # Changes follow each other for 20 s, too fast for any block to get through.
    for n in range(800):
        bench.source.apply(ReceiverSettings(100_000_001 + n, 0.0))
        bench.send()
    time.sleep(0.1)
    assert reader.is_alive()
    bench.send(3)
    reader.join(timeout=5)
    assert found[0].center_frequency_hz == 100_000_800
    bench.received()
    bench.now_s += 3.1
    with pytest.raises(TimeoutError, match="nothing for 3 s"):
        bench.source.read_block()


def test_a_full_queue_counts_its_losses(bench) -> None:
    bench.send(QUEUE_BLOCKS + 3)
    bench.received()
    bench.send()
    assert bench.received()[0].lost_samples == 3 * SAMPLES_PER_BLOCK


def test_the_end_of_the_reading_is_a_failure(bench) -> None:
    bench.dongle.end = OSError("unplugged")
    bench.dongle.cancel()
    with pytest.raises(OSError, match="unplugged"):
        bench.source.read_block()


def test_closing_ends_the_reading_then_closes_the_dongle(bench) -> None:
    bench.source.close()
    assert bench.dongle.closed
    assert not bench.source._reader.is_alive()


def test_a_dongle_that_comes_back_takes_the_last_settings(bench) -> None:
    bench.source.apply(ReceiverSettings(101_300_000, 1.4))
    for _ in range(2):
        bench.send(3)
        bench.source.close()
        bench.refusals = [SourceAbsent("SDR not found")]
        with pytest.raises(SourceAbsent):
            bench.source.open()
        bench.now_s += 30
        bench.source.open()
        assert bench.dongle.calls == [("frequency", 101_300_000), ("gain", 1.4)]
        bench.send(200)
        blocks = bench.received()
        # Neither the samples of the former dongle nor 30 s of losses.
        assert int(blocks[0].samples[0]) == (bench.sent - 199) % 256
        assert (blocks[0].center_frequency_hz, blocks[0].gain_db) == (101_300_000, 1.4)
        assert bench.source._lost == (199 - QUEUE_BLOCKS) * SAMPLES_PER_BLOCK  # not read in time
        bench.send()
        bench.received()


def test_another_dongle_takes_the_closest_settings(bench) -> None:
    bench.source.apply(ReceiverSettings(1_700_000_000, 49.6))
    bench.source.close()
    bench.limits = ReceiverLimits(52_000_000, 1_100_000_000, (-1.0, 42.0))
    bench.source.open()
    assert bench.source.settings == ReceiverSettings(1_100_000_000, 42.0)


def test_a_dongle_that_fails_while_it_is_set_up_is_released(bench) -> None:
    bench.source.apply(ReceiverSettings(101_300_000, 1.4))
    bench.source.close()
    bench.opening_failures = [None, OSError("Pipe error")]
    with pytest.raises(OSError, match="Pipe error"):
        bench.source.open()
    assert bench.dongle.closed
    assert bench.source.settings == ReceiverSettings(101_300_000, 1.4)
    bench.source.open()
    assert bench.source.settings == ReceiverSettings(101_300_000, 1.4)


def test_a_closed_source_refuses_a_setting(bench) -> None:
    bench.source.close()
    with pytest.raises(SourceUnavailable):
        bench.source.apply(ReceiverSettings(101_300_000, 0.0))
    assert bench.source.settings == ReceiverSettings(100_000_000, 0.0)


def test_a_dongle_whose_reading_never_ends_is_not_opened_twice(bench, monkeypatch) -> None:
    monkeypatch.setattr("sdrlab.adapters.outbound.rtlsdr._CLOSE_LIMIT_S", 0.01)
    stuck = bench.dongle
    monkeypatch.setattr(stuck, "cancel", lambda: None)
    bench.source.close()
    assert not stuck.closed
    with pytest.raises(OSError, match="sent nothing"):
        bench.source.open()
    assert bench.dongles == [stuck]
    monkeypatch.undo()
    bench.source.open()
    assert stuck.closed
    assert bench.dongles == [stuck, bench.dongle]


def play(arrivals: list[tuple[float, int]], rate: int = RATE) -> int:
    clock = StreamClock(rate)
    return sum(clock.add(count, now_s) for now_s, count in arrivals)


def test_one_percent_of_losses_is_measured() -> None:
    random = np.random.default_rng(1)
    arrivals, lost = [], 0
    for n in range(1, round(60 / BLOCK_S)):
        missing = int(random.integers(0, 2 * SAMPLES_PER_BLOCK // 100))
        lost += missing
        jitter_s = random.exponential(0.002)
        arrivals.append((n * BLOCK_S + jitter_s, SAMPLES_PER_BLOCK - missing))
    assert play(arrivals) == pytest.approx(lost, rel=0.1)


@pytest.mark.parametrize("held", [1, 15])
def test_a_late_delivery_that_is_caught_up_is_not_a_loss(held: int) -> None:
    arrivals = [
        ((max(n, 100 + held) if 100 <= n < 100 + held else n) * BLOCK_S, SAMPLES_PER_BLOCK)
        for n in range(1, 1000)
    ]
    assert play(arrivals) == 0


def test_clocks_that_disagree_lose_nothing_in_an_hour() -> None:
    blocks = round(3600 / BLOCK_S)
    assert play([(n * BLOCK_S * (1 + 50e-6), SAMPLES_PER_BLOCK) for n in range(1, blocks)]) == 0


def test_a_lost_transfer_is_counted_once() -> None:
    arrivals = [(n * BLOCK_S, SAMPLES_PER_BLOCK) for n in range(1, 1000) if n != 300]
    assert play(arrivals) == pytest.approx(SAMPLES_PER_BLOCK, rel=0.02)


class FakeLibrary:
    """The functions of librtlsdr that the dongle calls directly."""

    def __init__(self) -> None:
        self.frequency_hz = self.gain = 0
        self.result = 0
        self.dongles = 1
        self.open_result = 0
        self.closed: list[object] = []

    def rtlsdr_get_device_count(self) -> int:
        return self.dongles

    def rtlsdr_close(self, device) -> int:
        self.closed.append(device)
        return 0

    def rtlsdr_reset_buffer(self, _device) -> int:
        return 0

    def rtlsdr_set_center_freq(self, _device, frequency_hz: int) -> int:
        self.frequency_hz = frequency_hz
        return self.result

    def rtlsdr_get_center_freq(self, _device) -> int:
        return self.frequency_hz

    def rtlsdr_set_tuner_gain(self, _device, gain: int) -> int:
        self.gain = gain
        return self.result

    def rtlsdr_get_tuner_gain(self, _device) -> int:
        return self.gain


@pytest.fixture
def library(monkeypatch) -> FakeLibrary:
    """Stand in for pyrtlsdr, which cannot be imported without librtlsdr."""

    class LibUSBError(OSError):
        def __init__(self, code: int, message: str) -> None:
            super().__init__(f"<{code}> {message}")

    class Device:
        sample_rate = 0.0
        gain_values = (0, 9, 14, 496)

        def open(self) -> None:
            if library.open_result < 0:
                raise LibUSBError(library.open_result, "Could not open SDR")
            self.dev_p = "device"
            if library.result < 0:
                self.close()  # as pyrtlsdr does when a first setting fails
                raise LibUSBError(library.result, "Could not set sample rate")

        def read_bytes_async(self, on_samples, size: int) -> None:
            on_samples(b"samples", self)
            if library.result < 0:
                self.close()
                raise LibUSBError(library.result, "Could not read")

        def get_tuner_type(self) -> int:
            return 5

        def set_manual_gain_enabled(self, enabled: bool) -> None:
            assert enabled

    library = FakeLibrary()
    package = SimpleNamespace(RtlSdr=Device, librtlsdr=library)
    monkeypatch.setitem(sys.modules, "rtlsdr", package)
    monkeypatch.setitem(sys.modules, "rtlsdr.rtlsdr", SimpleNamespace(LibUSBError=LibUSBError))
    return library


def test_the_dongle_speaks_the_units_of_the_library(library) -> None:
    dongle = RtlSdrDongle(RATE)
    assert dongle.sample_rate_hz == RATE
    assert dongle.limits == ReceiverLimits(24_000_000, 1_766_000_000, (0.0, 0.9, 1.4, 49.6))
    assert dongle.set_center_frequency(100_000_123) == 100_000_123
    assert dongle.set_gain(49.6) == 49.6
    assert library.gain == 496


def test_a_refusal_of_the_library_keeps_the_dongle_open(library) -> None:
    dongle = RtlSdrDongle(RATE)
    library.result = -9
    with pytest.raises(OSError, match="<-9> Could not set center_freq to 101000000 Hz"):
        dongle.set_center_frequency(101_000_000)
    library.result = 0
    assert dongle.set_center_frequency(100_000_000) == 100_000_000


def test_no_dongle_is_told_apart_from_one_that_does_not_open(library) -> None:
    library.open_result = -6
    with pytest.raises(OSError, match=r"^<-6> Could not open SDR$"):
        RtlSdrDongle(RATE)
    assert library.closed == []  # nothing was opened
    library.dongles = 0
    with pytest.raises(SourceAbsent, match=r"^SDR not found$"):
        RtlSdrDongle(RATE)


def test_a_dongle_that_fails_after_its_opening_is_closed_once(library) -> None:
    library.result = -1
    with pytest.raises(OSError, match="<-1> Could not set sample rate"):
        RtlSdrDongle(RATE)
    assert library.closed == ["device"]


@pytest.mark.parametrize("result", [0, -1])
def test_the_reading_of_an_unplugged_dongle_ends_with_its_absence(library, result: int) -> None:
    dongle, received = RtlSdrDongle(RATE), []
    library.dongles, library.result = 0, result
    with pytest.raises(SourceAbsent):
        dongle.read(received.append, 1024)
    assert received == [b"samples"]
    # A setting may still be using it: only the source closes it.
    assert library.closed == []
    dongle.close()
    dongle.close()
    assert library.closed == ["device"]


def test_a_failed_reading_keeps_its_message_while_the_dongle_is_there(library) -> None:
    dongle = RtlSdrDongle(RATE)
    library.result = -9
    with pytest.raises(OSError, match="<-9> Could not read"):
        dongle.read(lambda _: None, 1024)

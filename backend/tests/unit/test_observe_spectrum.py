import threading
import time
from collections.abc import Callable

import numpy as np
import pytest

from sdrlab.core.domain import IqBlock, SourceFailure
from sdrlab.core.ports import SourceAbsent
from sdrlab.core.usecases import observe_spectrum
from sdrlab.core.usecases.observe_spectrum import QUEUE_BLOCKS, SpectrumObserver, _LossReport

BLOCK_SAMPLES = 120_000


class Journal:
    def __init__(self) -> None:
        self.entries: list[tuple[str, dict]] = []

    def write(self, event: str, **fields: object) -> None:
        self.entries.append((event, fields))


class ListedSource:
    """Deliver `blocks` blocks at full speed, then wait for the end."""

    kind = "simulated"

    def __init__(self, blocks: int, failure: Exception | None = None) -> None:
        self._left = blocks
        self._failure = failure
        self.exhausted = threading.Event()
        self._closed = threading.Event()

    def open(self) -> None: ...

    def read_block(self) -> IqBlock:
        if self._left == 0:
            if self._failure:
                raise self._failure
            self.exhausted.set()
            self._closed.wait()
        self._left -= 1
        samples = np.zeros(2 * BLOCK_SAMPLES, "<i2")
        return IqBlock(samples, "ci16_le", 100_000_000, 2_400_000, 28.0, 0)

    def close(self) -> None:
        self._closed.set()


def test_a_slow_computation_loses_blocks_without_blocking_the_acquisition() -> None:
    journal, release, lines = Journal(), threading.Event(), []

    def publish(line: object, _saturated: bool, _lost: int) -> None:
        release.wait()
        lines.append(line)

    source = ListedSource(QUEUE_BLOCKS + 11)
    observer = SpectrumObserver(source, journal, 8, publish, lambda *_: None, lambda: None)
    observer.start()
    assert source.exhausted.wait(10)  # nothing was published yet: the acquisition did not wait
    observer._losses.report_if_due(time.monotonic() + 10)
    release.set()
    observer.stop()

    lost = sum(fields["count"] for _, fields in journal.entries)
    # One block may already be in the hands of the computation.
    assert lost in (10 * BLOCK_SAMPLES, 11 * BLOCK_SAMPLES)
    assert observer._losses.total == lost
    assert {fields["stage"] for _, fields in journal.entries} == {"queue"}


def test_losses_are_grouped_once_per_second() -> None:
    journal = Journal()
    losses = _LossReport(journal)
    for now_s, count in [(0.0, 5), (0.3, 7), (0.9, 1), (1.0, 0), (5.0, 0)]:
        losses.add("source", count)
        losses.report_if_due(now_s)
    assert journal.entries == [
        ("samples_lost", {"count": 5, "stage": "source"}),
        ("samples_lost", {"count": 8, "stage": "source"}),
    ]


def test_a_bug_stops_the_application(monkeypatch) -> None:
    monkeypatch.setattr(threading, "excepthook", lambda _: None)
    failed = threading.Event()
    source = ListedSource(1, failure=RuntimeError("a bug"))
    journal = Journal()
    observer = SpectrumObserver(source, journal, 8, lambda *_: None, lambda *_: None, failed.set)
    observer._losses.add("source", 1000)
    observer._losses._last_report_s = time.monotonic()  # too early for the next entry
    observer.start()
    assert failed.wait(5)
    observer.stop()
    # The losses counted just before the failure are not forgotten.
    assert journal.entries == [("samples_lost", {"count": 1000, "stage": "source"})]


class ScriptedSource:
    """Each opening, then each reading, does the next step: a value of samples, or an error."""

    kind = "rtlsdr"

    def __init__(self, *openings: OSError | list[int | OSError]) -> None:
        self._openings = list(openings)
        self._steps: list[int | OSError] = []
        self.closings = 0
        self.done = threading.Event()
        self._closed = threading.Event()

    def open(self) -> None:
        opening = self._openings.pop(0)
        if isinstance(opening, OSError):
            raise opening
        self._steps = list(opening)

    def read_block(self) -> IqBlock:
        if not self._steps:
            self.done.set()
            self._closed.wait(10)
            raise OSError("closed")
        step = self._steps.pop(0)
        if isinstance(step, OSError):
            raise step
        samples = np.full(2 * BLOCK_SAMPLES, step, "<i2")
        return IqBlock(samples, "ci16_le", 100_000_000, 2_400_000, 28.0, 0)

    def close(self) -> None:
        self.closings += 1
        if self.done.is_set():
            self._closed.set()


def wait_for(reached: Callable[[], bool]) -> None:
    deadline = time.monotonic() + 5
    while not reached():
        assert time.monotonic() < deadline
        time.sleep(0.005)


@pytest.fixture
def quick_retries(monkeypatch) -> None:
    monkeypatch.setattr(observe_spectrum, "RETRY_INTERVAL_S", 0.01)


def test_a_source_is_opened_again_until_it_works(quick_retries) -> None:
    absent, busy = SourceAbsent("none"), OSError("busy")
    source = ScriptedSource(absent, absent, busy, busy, [1, 1, OSError("unplugged")], absent, [1])
    journal, seen = Journal(), []
    observer = SpectrumObserver(
        source,
        journal,
        8,
        lambda line, *_: seen.append("line"),
        lambda failure, _lost: seen.append(failure),
        lambda: seen.append("crash"),
    )
    observer.start()
    assert observer.failure == SourceFailure(True, "none")
    assert source.done.wait(5)
    wait_for(lambda: seen[-1] == "line")
    assert observer.failure is None
    observer.stop()

    # One event per change, however many times the source was tried.
    assert journal.entries == [
        ("source_absent", {"message": "none"}),
        ("source_failed", {"message": "busy"}),
        ("source_available", {}),
        ("source_failed", {"message": "unplugged"}),
        ("source_absent", {"message": "none"}),
        ("source_available", {}),
    ]
    assert [step for step in seen if step != "line"] == [
        SourceFailure(True, "none"),
        SourceFailure(False, "busy"),
        SourceFailure(False, "unplugged"),
        SourceFailure(True, "none"),
    ]


def test_an_opened_source_that_stays_silent_is_not_back(quick_retries) -> None:
    silent = [TimeoutError("silent")]
    source = ScriptedSource(silent, silent, silent, [1])
    journal = Journal()
    observer = SpectrumObserver(source, journal, 8, lambda *_: None, lambda *_: None, lambda: None)
    observer.start()
    assert source.done.wait(5)
    observer.stop()
    assert [event for event, _ in journal.entries] == ["source_failed", "source_available"]


def test_nothing_received_before_a_failure_is_published_after_it(quick_retries) -> None:
    computing, failed = threading.Event(), threading.Event()
    seen = []

    def publish(line: object, saturated: bool, _lost: int) -> None:
        seen.append((line.number, saturated))
        if len(seen) == 1:
            computing.set()

    class Source(ScriptedSource):
        def read_block(self) -> IqBlock:
            if isinstance(self._steps[0] if self._steps else None, OSError):
                computing.wait(5)
            return super().read_block()

    # Saturated samples wait in the queue when the source fails, and quiet ones follow.
    source = Source([32767] * 20 + [OSError("unplugged")], [1, 1])
    observer = SpectrumObserver(
        source,
        Journal(),
        8,
        publish,
        lambda *_: (seen.append("failure"), failed.set()),
        lambda: None,
    )
    observer.start()
    assert failed.wait(5) and source.done.wait(5)
    wait_for(lambda: seen[-1] != "failure")
    observer.stop()
    after = seen[seen.index("failure") + 1 :]
    assert after and not any(saturated for _, saturated in after)
    numbers = [step[0] for step in seen if step != "failure"]
    assert numbers == sorted(set(numbers))

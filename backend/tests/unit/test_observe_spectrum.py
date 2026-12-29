import threading
import time

import numpy as np

from sdrlab.core.domain import IqBlock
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
    observer = SpectrumObserver(source, journal, 8, publish, lambda: None)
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


def test_a_failing_source_stops_the_application(monkeypatch) -> None:
    monkeypatch.setattr(threading, "excepthook", lambda _: None)
    failed = threading.Event()
    source = ListedSource(1, failure=OSError("unplugged"))
    journal = Journal()
    observer = SpectrumObserver(source, journal, 8, lambda _: None, failed.set)
    observer._losses.add("source", 1000)
    observer._losses._last_report_s = time.monotonic()  # too early for the next entry
    observer.start()
    assert failed.wait(5)
    observer.stop()
    # The losses counted just before the failure are not forgotten.
    assert journal.entries == [("samples_lost", {"count": 1000, "stage": "source"})]

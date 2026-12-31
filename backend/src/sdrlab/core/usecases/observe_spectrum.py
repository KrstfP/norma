"""Turn an IQ source into a live stream of spectrum lines."""

import queue
import threading
import time
from collections.abc import Callable
from dataclasses import replace
from typing import Protocol

from ..domain import IqBlock, LineBuilder, SaturationMeter, SourceFailure, SpectrumLine
from ..ports import IqSource, Journal, SourceAbsent

QUEUE_BLOCKS = 32  # 0.9 s of samples at 2.4 MS/s
LOSS_REPORT_INTERVAL_S = 1.0
RETRY_INTERVAL_S = 1.0


class SignalListener(Protocol):
    """Gets the same blocks as the spectrum. A reception ends with each failure of the source."""

    def add(self, reception: int, block: IqBlock) -> None:
        """Called from the computing thread. A late one drops samples."""
        ...

    def interrupt(self, reception: int) -> None:
        """The source fails. The next blocks will belong to this reception."""
        ...


class SpectrumObserver:
    """Acquire samples in one thread and compute lines in another (AD-1, AD-4).

    Acquisition never waits: when the computation is late, whole blocks are dropped and counted.
    `publish` gets each line, whether the signal saturates, and the samples lost since the start.

    A source that fails is opened again until it works. `publish_failure` gets each new cause, and
    the samples lost since the start: no older line is published after it. `on_crash` is called
    for any other error, from the thread that met it.
    """

    def __init__(
        self,
        source: IqSource,
        journal: Journal,
        ffts_per_line: int,
        publish: Callable[[SpectrumLine, bool, int], None],
        publish_failure: Callable[[SourceFailure, int], None],
        on_crash: Callable[[], None],
        listener: SignalListener | None = None,
    ) -> None:
        self.failure: SourceFailure | None = None  # until the first samples that follow it
        self._source = source
        self._journal = journal
        self._builder = LineBuilder(ffts_per_line)
        self._saturation = SaturationMeter()
        self._publish = publish
        self._publish_failure = publish_failure
        self._on_crash = on_crash
        self._listener = listener
        self._losses = _LossReport(journal)
        # Each block comes with the reception it belongs to: a failure starts a new one.
        self._blocks: queue.Queue[tuple[int, IqBlock, float]] = queue.Queue(QUEUE_BLOCKS)
        self._reception = 0
        self._publishing = threading.Lock()
        self._stopping = threading.Event()
        self._threads = [
            threading.Thread(target=self._guard, args=(work,), name=work.__name__, daemon=True)
            for work in (self._acquire, self._compute)
        ]

    def start(self) -> None:
        self._opened = self._open()
        for thread in self._threads:
            thread.start()

    def stop(self) -> None:
        self._stopping.set()
        self._source.close()
        for thread in self._threads:
            thread.join(timeout=2)

    def _guard(self, work: Callable[[], None]) -> None:
        try:
            work()
        except Exception:
            if self._stopping.is_set():
                return  # closing the source may interrupt a read
            self._on_crash()
            raise

    def _open(self) -> bool:
        try:
            self._source.open()
        except OSError as error:
            self._fail(error)
            return False
        return True

    def _fail(self, error: OSError) -> None:
        """Announce the failure, once for as long as its cause stays the same."""
        failure = SourceFailure(isinstance(error, SourceAbsent), str(error) or type(error).__name__)
        if self._stopping.is_set() or failure == self.failure:
            return
        self._losses.report()
        with self._publishing:
            self._reception += 1
            self.failure = failure
            if self._listener:
                self._listener.interrupt(self._reception)
            self._publish_failure(failure, self._losses.total)
        event = "source_absent" if failure.absent else "source_failed"
        self._journal.write(event, message=failure.message)

    def _acquire(self) -> None:
        try:
            while not self._stopping.is_set():
                if self._opened or self._open():
                    self._opened = False
                    try:
                        self._read_blocks()
                    except OSError as error:
                        self._fail(error)  # before closing, which may take time
                    self._source.close()
                self._stopping.wait(RETRY_INTERVAL_S)
        finally:
            self._losses.report()

    def _read_blocks(self) -> None:
        dropped = 0  # samples missing before the next block handed to the computation
        while not self._stopping.is_set():
            block = self._source.read_block()
            end_time_s = time.time()
            if self.failure:
                self.failure = None
                self._journal.write("source_available")
            self._losses.add("source", block.lost_samples)
            if dropped:
                block = replace(block, lost_samples=block.lost_samples + dropped)
            try:
                self._blocks.put_nowait((self._reception, block, end_time_s))
                dropped = 0
            except queue.Full:
                self._losses.add("queue", block.sample_count)
                dropped = block.lost_samples + block.sample_count
            self._losses.report_if_due(time.monotonic())

    def _compute(self) -> None:
        current = self._reception
        while not self._stopping.is_set():
            try:
                reception, block, end_time_s = self._blocks.get(timeout=0.5)
            except queue.Empty:
                continue
            if reception != self._reception:
                continue
            if reception != current:
                current = reception
                self._saturation = SaturationMeter()
                block = replace(block, restarted=True)
            saturated = self._saturation.add(block)
            for line in self._builder.add(block, end_time_s):
                with self._publishing:
                    if reception == self._reception:
                        self._publish(line, saturated, self._losses.total)
            if self._listener:
                self._listener.add(reception, block)


class _LossReport:
    """Group the losses so that the journal gets at most one entry per second and stage."""

    def __init__(self, journal: Journal) -> None:
        self._journal = journal
        self._counts = {"source": 0, "queue": 0}
        self._last_report_s = float("-inf")
        self.total = 0  # since the start

    def add(self, stage: str, count: int) -> None:
        self._counts[stage] += count
        self.total += count

    def report_if_due(self, now_s: float) -> None:
        if any(self._counts.values()) and now_s - self._last_report_s >= LOSS_REPORT_INTERVAL_S:
            self.report()
            self._last_report_s = now_s

    def report(self) -> None:
        for stage, count in self._counts.items():
            if count:
                self._journal.write("samples_lost", count=count, stage=stage)
                self._counts[stage] = 0

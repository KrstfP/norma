"""Turn an IQ source into a live stream of spectrum lines."""

import queue
import threading
import time
from collections.abc import Callable
from dataclasses import replace

from ..domain import IqBlock, LineBuilder, SaturationMeter, SpectrumLine
from ..ports import IqSource, Journal

QUEUE_BLOCKS = 32  # 0.9 s of samples at 2.4 MS/s
LOSS_REPORT_INTERVAL_S = 1.0


class SpectrumObserver:
    """Acquire samples in one thread and compute lines in another (AD-1, AD-4).

    Acquisition never waits: when the computation is late, whole blocks are dropped and counted.
    `publish` gets each line, whether the signal saturates, and the samples lost since the start.
    It is called from the computation thread, `on_failure` from the thread that failed.
    """

    def __init__(
        self,
        source: IqSource,
        journal: Journal,
        ffts_per_line: int,
        publish: Callable[[SpectrumLine, bool, int], None],
        on_failure: Callable[[], None],
    ) -> None:
        self._source = source
        self._builder = LineBuilder(ffts_per_line)
        self._saturation = SaturationMeter()
        self._publish = publish
        self._on_failure = on_failure
        self._losses = _LossReport(journal)
        self._blocks: queue.Queue[tuple[IqBlock, float]] = queue.Queue(QUEUE_BLOCKS)
        self._stopping = threading.Event()
        self._threads = [
            threading.Thread(target=self._guard, args=(work,), name=work.__name__, daemon=True)
            for work in (self._acquire, self._compute)
        ]

    def start(self) -> None:
        self._source.open()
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
            self._on_failure()
            raise

    def _acquire(self) -> None:
        try:
            self._read_blocks()
        finally:
            self._losses.report()

    def _read_blocks(self) -> None:
        dropped = 0  # samples missing before the next block handed to the computation
        while not self._stopping.is_set():
            block = self._source.read_block()
            end_time_s = time.time()
            self._losses.add("source", block.lost_samples)
            if dropped:
                block = replace(block, lost_samples=block.lost_samples + dropped)
            try:
                self._blocks.put_nowait((block, end_time_s))
                dropped = 0
            except queue.Full:
                self._losses.add("queue", block.sample_count)
                dropped = block.lost_samples + block.sample_count
            self._losses.report_if_due(time.monotonic())

    def _compute(self) -> None:
        while not self._stopping.is_set():
            try:
                block, end_time_s = self._blocks.get(timeout=0.5)
            except queue.Empty:
                continue
            saturated = self._saturation.add(block)
            for line in self._builder.add(block, end_time_s):
                self._publish(line, saturated, self._losses.total)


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

"""Find the losses of a receiver by comparing its samples with the elapsed time (AD-5)."""

# A late block arrives within this time, or its samples are lost: the driver holds less.
WINDOW_S = 2.0
# Clocks of the receiver and of the computer that disagree this much lose nothing.
DRIFT = 100e-6
# Smaller gaps wait until they add up: they may come from the scheduling of the computer.
MIN_GAP_S = 0.005


class StreamClock:
    """Tell where a stream should be at any time, and how many samples it has lost.

    A late delivery is caught up within a window, a loss is not: only the earliest block of each
    window counts.
    """

    def __init__(self, sample_rate_hz: int) -> None:
        self._rate = sample_rate_hz
        self.position = 0  # samples taken since the start, losses included
        self._start_s = float("nan")  # when sample 0 was taken, seen from blocks on time
        self._earliest_s = float("inf")  # the same, seen from the blocks of this window
        self._window_end_s = 0.0

    def add(self, count: int, now_s: float) -> int:
        """Add a block that arrives at `now_s`. Return the losses found, 0 most of the time."""
        self.position += count
        start_s = now_s - self.position / self._rate
        if self.position == count:  # the first block
            self._start_s = start_s
            self._window_end_s = now_s + WINDOW_S
        self._earliest_s = min(self._earliest_s, start_s)
        if now_s < self._window_end_s:
            return 0

        gap_s = self._earliest_s - self._start_s
        elapsed_s = now_s - self._window_end_s + WINDOW_S
        self._earliest_s = float("inf")
        self._window_end_s = now_s + WINDOW_S
        drift_s = min(gap_s, DRIFT * elapsed_s)  # negative when the first blocks were late
        self._start_s += drift_s
        gap_s -= drift_s
        if gap_s < MIN_GAP_S:
            return 0
        lost = round(gap_s * self._rate)
        self.position += lost
        return lost

    def position_at(self, now_s: float) -> float:
        """Return the position of the sample taken at `now_s`. Needs a first block."""
        return (now_s - min(self._start_s, self._earliest_s)) * self._rate

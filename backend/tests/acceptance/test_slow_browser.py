"""Story 1: a browser blocked for 30 s disturbs nothing and comes back to live lines (E01-REQ-07).

The three tests read the same 35-second run.
"""

import functools
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from itertools import pairwise

import pytest

from harness import LINES_PER_SECOND, Display, Line, SdrLab

BLOCKED_S = 30
OBSERVED_S = 35
MAX_OLD_LINES = 10


@dataclass(frozen=True)
class Run:
    active: list[Line]
    before_block: list[Line]
    after_block: list[Line]
    journal: list[dict]
    active_page: str


@functools.cache
def blocked_browser_run() -> Run:
    with (
        SdrLab() as app,
        Display(app) as active,
        Display(app) as slow,
        ThreadPoolExecutor(1) as pool,
    ):
        active_lines = pool.submit(active.read, seconds=OBSERVED_S)
        before = slow.read(seconds=2)
        time.sleep(BLOCKED_S)
        after = slow.read(seconds=2)
        return Run(active_lines.result(), before, after, app.journal(), active.page)


# Red scaffold: awaiting the implementation of story 1.
@pytest.mark.skip(reason="red: story 1 is not implemented yet")
def test_1_1_api_011_no_sample_is_lost() -> None:
    """[P1] E01-REQ-07"""
    events = [entry["event"] for entry in blocked_browser_run().journal]
    assert "app_started" in events  # the journal works, so its silence means something
    assert "samples_lost" not in events


# Red scaffold: awaiting the implementation of story 1.
@pytest.mark.skip(reason="red: story 1 is not implemented yet")
def test_1_1_api_012_the_other_browser_sees_no_gap() -> None:
    """[P1] E01-REQ-07"""
    run = blocked_browser_run()
    assert len(run.active) == pytest.approx(OBSERVED_S * LINES_PER_SECOND, rel=0.1)
    assert all(after.number == before.number + 1 for before, after in pairwise(run.active))
    assert max(after.received_s - before.received_s for before, after in pairwise(run.active)) < 1
    interrupted = [e["page"] for e in run.journal if e["event"] == "display_interrupted"]
    assert run.active_page not in interrupted


# Red scaffold: awaiting the implementation of story 1.
@pytest.mark.skip(reason="red: story 1 is not implemented yet")
def test_1_1_api_013_the_blocked_browser_returns_to_live_lines() -> None:
    """[P1] E01-REQ-07"""
    run = blocked_browser_run()
    received = run.before_block + run.after_block
    skipped = sum(after.number - before.number - 1 for before, after in pairwise(received))
    assert skipped > 0, "no line was dropped: the block proved nothing"
    live = run.after_block[MAX_OLD_LINES:]
    assert len(live) >= LINES_PER_SECOND
    assert max(line.age_s for line in live) < 1

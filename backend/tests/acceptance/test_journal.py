"""Story 1: the journal records display interruptions and lost samples (E01-REQ-09, E01-REQ-10)."""

import functools
import time
from dataclasses import dataclass

import pytest

from harness import Display, SdrLab, parse_utc

SUSPENDED_S = 3


@dataclass(frozen=True)
class Run:
    last_line_s: float  # last line received before the suspension
    resume_s: float  # the source restarts
    first_line_s: float  # first line received after the suspension
    close_s: float
    page_events: list[dict]
    cut_events: list[dict]

    def only(self, event: str) -> dict:
        entries = [entry for entry in self.page_events if entry["event"] == event]
        assert len(entries) == 1, f"expected one {event}, got {self.page_events}"
        return entries[0]


@functools.cache
def suspended_then_closed_run() -> Run:
    """Suspend the stream of one page for 3 s, then close it. Then cut a second page abruptly."""
    with SdrLab(test_source=True) as app, Display(app) as display:
        before = display.read(seconds=2)
        app.command("suspend")
        before += display.read(seconds=SUSPENDED_S)
        resume_s = time.time()
        app.command("resume")
        after = display.read(seconds=2)
        close_s = time.time()
        display.close_page()

        with Display(app) as cut:
            cut.read(seconds=1)
            cut.cut()
        time.sleep(2.5)  # long enough for a late interruption of either page to be written
        assert before and after
        return Run(
            before[-1].received_s,
            resume_s,
            after[0].received_s,
            close_s,
            app.journal(page=display.page),
            app.journal(page=cut.page),
        )


# Red scaffold: awaiting the implementation of story 1.
@pytest.mark.skip(reason="red: story 1 is not implemented yet")
def test_1_1_api_014_an_interruption_is_recorded_while_it_lasts() -> None:
    """[P1] E01-REQ-09"""
    run = suspended_then_closed_run()
    entry = run.only("display_interrupted")
    since_s, written_s = parse_utc(entry["since"]), parse_utc(entry["time"])
    assert since_s == pytest.approx(run.last_line_s, abs=0.5)
    assert since_s + 0.95 <= written_s <= run.resume_s


# Red scaffold: awaiting the implementation of story 1.
@pytest.mark.skip(reason="red: story 1 is not implemented yet")
def test_1_1_api_015_the_resumption_is_recorded() -> None:
    """[P1] E01-REQ-09"""
    run = suspended_then_closed_run()
    written_s = parse_utc(run.only("display_resumed")["time"])
    assert written_s == pytest.approx(run.first_line_s, abs=0.5)


# Red scaffold: awaiting the implementation of story 1.
@pytest.mark.skip(reason="red: story 1 is not implemented yet")
def test_1_1_api_016_closing_the_page_is_not_an_interruption() -> None:
    """[P1] E01-REQ-09"""
    run = suspended_then_closed_run()
    assert parse_utc(run.only("display_closed")["time"]) == pytest.approx(run.close_s, abs=0.5)
    assert [entry["event"] for entry in run.page_events] == [
        "display_opened",
        "display_interrupted",
        "display_resumed",
        "display_closed",
    ]
    assert [entry["event"] for entry in run.cut_events] == ["display_opened", "display_interrupted"]


# Red scaffold: awaiting the implementation of story 1.
@pytest.mark.skip(reason="red: story 1 is not implemented yet")
def test_1_1_api_017_lost_samples_are_counted() -> None:
    """[P1] E01-REQ-10"""
    with SdrLab(test_source=True) as app:
        time.sleep(1)
        declared_s = time.time()
        app.command("lose 1000")
        time.sleep(3)
        entries = [e for e in app.journal("samples_lost") if e["stage"] == "source"]
    assert sum(entry["count"] for entry in entries) == 1000
    for entry in entries:
        assert 0 <= parse_utc(entry["time"]) - declared_s < 2

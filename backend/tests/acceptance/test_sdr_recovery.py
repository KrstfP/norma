"""Epic 2, story 2: why the SDR does not work, and its return, on a simulated driver.

E02-REQ-18 to 25. The screen, with E02-REQ-22 and 26, is in frontend/tests/acceptance.
"""

import time
from collections.abc import Iterator
from dataclasses import dataclass

import pytest

from harness import Display, Line, SdrLab, parse_utc
from test_sdr import (
    CARRIER_DBFS,
    CARRIER_HZ,
    MARKER_OFFSET_HZ,
    QUIET_DBFS,
    START_HZ,
    journal_losses,
    level_near,
    tune,
)

FAILURE_LIMIT_S = 5
RETURN_LIMIT_S = 10
OUTAGE_S = 30
ABSENT = {"code": "absent", "message": "SDR not found"}
# Awkward on purpose: it must come out of the application as it went in.
DRIVER_MESSAGE = '<LIBUSB_ERROR_BUSY (-6)>: "Resource busy" é & 100 %'
FAILED = {"code": "failed", "message": DRIVER_MESSAGE}
SOURCE_EVENTS = ("source_absent", "source_failed", "source_available")


def wait_error(display: Display, seconds: float = FAILURE_LIMIT_S) -> dict:
    display.wait_state(lambda state: state["source"]["error"] is not None, seconds=seconds)
    return display.state["source"]["error"]


def wait_return(display: Display, seconds: float = RETURN_LIMIT_S) -> Line:
    """Return the first line. The state that comes with it must have no error any more."""
    display.wait_state(lambda state: state["source"]["error"] is None, seconds=seconds)
    return display.wait(lambda *_: True, seconds=1)


def source_events(app: SdrLab) -> list[dict]:
    return [entry for entry in app.journal() if entry["event"] in SOURCE_EVENTS]


def failed_attempts(app: SdrLab) -> int:
    return sum(result != "ok" for result in app.dongle("open"))


def assert_same_process(app: SdrLab) -> None:
    assert app.running
    assert len(app.journal("app_started")) == 1


@pytest.mark.parametrize(
    ("command", "error"), [("unplug", ABSENT), (f"fail {DRIVER_MESSAGE}", FAILED)]
)
def test_2_2_api_001_the_application_starts_without_a_working_sdr(
    command: str, error: dict
) -> None:
    """[P1] E02-REQ-04, E02-REQ-18, E02-REQ-19, E02-REQ-21, E02-REQ-22, E02-REQ-23"""
    with SdrLab(test_dongle=True, dongle_command=command) as app, Display(app) as display:
        assert wait_error(display) == error
        assert display.read(seconds=3.5) == []
        assert failed_attempts(app) >= 3, "the application looks for the SDR"
        assert display.state["source"] == {"kind": "rtlsdr", "error": error}
        for name in ("center_frequency_hz", "sample_rate_hz", "gain_db", "limits"):
            assert display.state[name] is None
        assert app.request()[0] == 200
        status, answer = app.tune({"center_frequency_hz": 101_300_000})
        assert (status, answer["code"]) == (503, "source_unavailable")
        with Display(app) as newcomer:
            assert wait_error(newcomer, seconds=1) == error

        app.command("plug")
        line = wait_return(display)
        assert (line.center_frequency_hz, line.gain_db) == (START_HZ, 0)
        assert app.dongle("set") == [("center_frequency_hz", START_HZ), ("gain_db", 0.0)]
        assert level_near(line, CARRIER_HZ) == pytest.approx(CARRIER_DBFS, abs=2)
        assert display.state["limits"]["max_center_frequency_hz"] == 1_100_000_000
        assert_same_process(app)


def test_2_2_api_002_an_sdr_that_sends_nothing_more_is_in_error() -> None:
    """[P1] E02-REQ-19, E02-REQ-20, E02-REQ-23, E02-REQ-25"""
    with SdrLab(test_dongle=True) as app, Display(app) as display:
        display.read(seconds=1)
        app.command("mute")
        error = wait_error(display)
        assert error["code"] == "failed"
        assert error["message"]
        # It opens again, and stays silent: it is not back.
        assert display.read(seconds=6) == []
        assert app.dongle("open").count("ok") >= 2
        assert display.state["source"]["error"] == error
        assert [event["event"] for event in source_events(app)] == ["source_failed"]
        assert_same_process(app)

        app.command("plug")
        wait_return(display)
        assert_same_process(app)


@pytest.mark.parametrize("command", ["unplug", "unplug silently"])
def test_2_2_api_003_an_sdr_unplugged_during_the_reception_is_announced(command: str) -> None:
    """[P1] E02-REQ-20: the reading fails, or falls silent"""
    with SdrLab(test_dongle=True) as app, Display(app) as display:
        display.read(seconds=1)
        reception = display.state["reception"]
        app.command(command)
        wait_error(display)
        assert display.state["reception"] > reception
        assert display.state["saturated"] is False
        assert display.read(seconds=3) == [], "no line follows the state that announces the failure"
        assert display.state["source"]["error"] == ABSENT, "the cause is the real one"
        assert_same_process(app)


@pytest.mark.parametrize("command", ["unplug", f"fail {DRIVER_MESSAGE}"])
def test_2_2_api_004_a_command_without_sdr_is_refused_and_changes_nothing(command: str) -> None:
    """[P1] E02-REQ-22"""
    with SdrLab(test_dongle=True) as app, Display(app) as display:
        display.read(seconds=0.5)
        tune(app, display, center_frequency_hz=101_300_000, gain_db=19.7)
        app.command(command)
        wait_error(display)
        sent = len(app.dongle("set"))
        for body in ({"center_frequency_hz": 99_000_000}, {"gain_db": 40.2}):
            status, answer = app.tune(body)
            assert (status, answer["code"]) == (503, "source_unavailable")
            assert answer["message"]
        display.read(seconds=1.2)  # the state comes at least once per second
        assert display.state["center_frequency_hz"] == 101_300_000
        assert display.state["gain_db"] == pytest.approx(19.7)

        app.command("plug")
        line = wait_return(display)
        assert (line.center_frequency_hz, line.gain_db) == (101_300_000, pytest.approx(19.7))
        assert set(app.dongle("set")[sent:]) == {
            ("center_frequency_hz", 101_300_000),
            ("gain_db", 19.7),
        }


@pytest.mark.parametrize("command", ["unplug", "unplug silently", f"fail {DRIVER_MESSAGE}", "mute"])
def test_2_2_api_005_the_sdr_comes_back_with_its_last_settings_twice(command: str) -> None:
    """[P1] E02-REQ-23, E02-REQ-24"""
    with SdrLab(test_dongle=True) as app, Display(app) as display:
        display.read(seconds=0.5)
        tune(app, display, center_frequency_hz=101_300_000)
        tune(app, display, gain_db=19.7)
        for _ in range(2):
            app.command(command)
            wait_error(display)
            sent = len(app.dongle("set"))
            app.command("plug")
            lines = [wait_return(display), *display.read(seconds=1)]
            assert set(app.dongle("set")[sent:]) == {
                ("center_frequency_hz", 101_300_000),
                ("gain_db", 19.7),
            }
            assert display.state["center_frequency_hz"] == 101_300_000
            assert display.state["gain_db"] == pytest.approx(19.7)
            for line in lines:
                assert line.center_frequency_hz == 101_300_000
                assert line.gain_db == pytest.approx(19.7)
                # Received with these settings, and not while they were changing.
                assert level_near(line, CARRIER_HZ) == pytest.approx(CARRIER_DBFS + 19.7, abs=2)
                assert level_near(line, line.center_frequency_hz + MARKER_OFFSET_HZ) < QUIET_DBFS


def test_2_2_api_006_each_new_cause_is_written_once() -> None:
    """[P2] E02-REQ-25"""
    with SdrLab(test_dongle=True) as app, Display(app) as display:
        display.read(seconds=0.5)
        for command, message in [
            ("fail first cause", "first cause"),
            ("fail second cause", "second cause"),
            ("unplug", "SDR not found"),
        ]:
            app.command(command)
            display.wait_state(
                lambda state, message=message: (
                    (state["source"]["error"] or {}).get("message") == message
                ),
                seconds=FAILURE_LIMIT_S,
            )
            attempts = failed_attempts(app)
            display.read(seconds=2.5)
            assert failed_attempts(app) >= attempts + 2
        app.command("plug")
        wait_return(display)
        assert [(event["event"], event.get("message")) for event in source_events(app)] == [
            ("source_failed", "first cause"),
            ("source_failed", "second cause"),
            ("source_absent", "SDR not found"),
            ("source_available", None),
        ]


# ---- One outage of 30 s, read by several tests ----


@dataclass(frozen=True)
class Outage:
    expected_event: str
    expected_message: str
    started_s: float
    ended_s: float
    failed_attempts: int
    source_events: list[dict]
    page_events: list[str]
    lost_before: int
    lost_after: int
    lost_in_journal: int


@pytest.fixture(scope="module", params=["absent", "failed"])
def outage(request: pytest.FixtureRequest) -> Iterator[Outage]:
    command, event, message = {
        "absent": ("unplug", "source_absent", "SDR not found"),
        "failed": (f"fail {DRIVER_MESSAGE}", "source_failed", DRIVER_MESSAGE),
    }[request.param]
    with SdrLab(test_dongle=True) as app, Display(app) as display:
        display.read(seconds=1)
        app.command("lose 1000")
        display.read(seconds=2)
        lost_before = display.state["lost_samples"]
        started_s = time.time()
        app.command(command)
        display.read(seconds=OUTAGE_S)
        attempts = failed_attempts(app)
        ended_s = time.time()
        app.command("plug")
        wait_return(display)
        display.read(seconds=6)  # a loss is announced at most 4 s later
        yield Outage(
            event,
            message,
            started_s,
            ended_s,
            attempts,
            source_events(app),
            [entry["event"] for entry in app.journal(page=display.page)],
            lost_before,
            display.state["lost_samples"],
            journal_losses(app),
        )


def test_2_2_api_007_an_outage_of_30_s_is_two_events_of_the_source(outage: Outage) -> None:
    """[P1] E02-REQ-25"""
    assert outage.failed_attempts >= 10, "many attempts, only one event"
    lost, back = outage.source_events
    assert (lost["event"], lost["message"]) == (outage.expected_event, outage.expected_message)
    assert back["event"] == "source_available"
    assert 0 <= parse_utc(lost["time"]) - outage.started_s < FAILURE_LIMIT_S
    assert 0 <= parse_utc(back["time"]) - outage.ended_s < RETURN_LIMIT_S


def test_2_2_api_008_an_outage_interrupts_the_display_once(outage: Outage) -> None:
    """[P1] Interruption in the journal"""
    assert outage.page_events == ["display_opened", "display_interrupted", "display_resumed"]


def test_2_2_api_009_the_time_without_sdr_is_not_a_loss(outage: Outage) -> None:
    """[P1] Losses"""
    assert outage.lost_before == 1000
    assert outage.lost_after == 1000
    assert outage.lost_in_journal == 1000

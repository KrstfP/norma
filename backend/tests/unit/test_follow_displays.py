from datetime import UTC, datetime

import pytest

from sdrlab.core.usecases.follow_displays import DisplayFollower


class Journal(list):
    def write(self, event: str, **fields: object) -> None:
        self.append((event.removeprefix("display_"), fields.get("since")))


class Clock:
    """The time that passes, and the UTC time, which may be corrected at any moment."""

    def __init__(self) -> None:
        self.elapsed_s = 0.0
        self.correction_s = 0.0

    def monotonic(self) -> float:
        return self.elapsed_s

    def utc_now(self) -> datetime:
        return at(self.elapsed_s + self.correction_s)


def at(seconds: float) -> datetime:
    return datetime.fromtimestamp(seconds, UTC)


@pytest.fixture
def journal() -> Journal:
    return Journal()


@pytest.fixture
def clock() -> Clock:
    return Clock()


@pytest.fixture
def follower(journal: Journal, clock: Clock) -> DisplayFollower:
    return DisplayFollower(journal, clock.monotonic, clock.utc_now)


def test_an_interruption_is_recorded_once_and_ends_with_a_confirmation(
    follower, journal, clock
) -> None:
    clock.elapsed_s = 10.0
    follower.confirmed("p", "a", 0)
    for clock.elapsed_s in (11.0, 11.5, 12.0):
        follower.check()
    follower.confirmed("p", "a", 0)
    follower.confirmed("p", "a", 0)
    assert journal == [("opened", None), ("interrupted", at(10.0)), ("resumed", None)]


@pytest.mark.parametrize("correction_s", [3600.0, -3600.0])
def test_setting_the_clock_is_not_an_interruption(follower, journal, clock, correction_s) -> None:
    # A Raspberry Pi has no battery-backed clock: it gets the time from the network after booting.
    follower.confirmed("p", "a", 0)
    clock.elapsed_s, clock.correction_s = 0.5, correction_s
    follower.check()
    assert journal == [("opened", None)]


def test_closing_the_page_is_not_an_interruption(follower, journal, clock) -> None:
    follower.confirmed("p", "a", 0)
    follower.disconnected("p", "a", page_closed=True)
    clock.elapsed_s = 10.0
    follower.check()
    assert journal == [("opened", None), ("closed", None)]


def test_a_broken_connection_is_an_interruption_until_the_page_returns(
    follower, journal, clock
) -> None:
    follower.confirmed("p", "a", 0)
    follower.disconnected("p", "a", page_closed=False)
    clock.elapsed_s = 10.0
    follower.check()
    follower.confirmed("p", "b", 1)
    assert journal == [("opened", None), ("interrupted", at(0.0)), ("resumed", None)]


def test_a_late_end_of_the_former_connection_changes_nothing(follower, journal, clock) -> None:
    follower.confirmed("p", "a", 0)
    clock.elapsed_s = 0.5
    follower.confirmed("p", "b", 1)
    follower.disconnected("p", "a", page_closed=True)
    clock.elapsed_s = 1.0
    follower.check()
    assert journal == [("opened", None), ("interrupted", at(0.0)), ("resumed", None)]


def test_a_page_known_to_a_former_backend_resumes(follower, journal) -> None:
    follower.confirmed("p", "a", 3)
    assert journal == [("resumed", None)]


def test_a_page_that_never_confirmed_is_not_recorded(follower, journal) -> None:
    follower.disconnected("p", "a", page_closed=False)
    assert journal == []

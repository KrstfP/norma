"""Epic 8, story 2: the sound of a stereo station made for the tests.

The station plays 1 kHz on the left and 3 kHz on the right.
"""

import time
from concurrent.futures import ThreadPoolExecutor
from itertools import pairwise

import numpy as np
import pytest

from harness import PACKETS_PER_SECOND, Display, Listener, Packet, SdrLab, tone_dbfs
from test_radio_commands import choose, open_radio, settled, wait_mode

LEFT_HZ, RIGHT_HZ = 1_000, 3_000
MIN_SEPARATION_DB = 20  # E08-REQ-06, chosen by the sponsor on 2026-12-30
AUDIBLE_DBFS = -40  # only tells a tone from silence or noise
MAX_UNCONFIRMED = 10
MAX_WAITING = 10
BLOCKED_S = 5


def next_sound(listener: Listener) -> list[Packet]:
    """Return 0.5 s of sound, once nothing older than the last command is left."""
    listener.read(seconds=5, count=PACKETS_PER_SECOND)
    packets = listener.read(seconds=5, count=PACKETS_PER_SECOND // 2)
    assert len(packets) == PACKETS_PER_SECOND // 2, "the sound stopped"
    return packets


def assert_stereo(packets: list[Packet]) -> None:
    (left_1k, right_1k), (left_3k, right_3k) = (tone_dbfs(packets, f) for f in (LEFT_HZ, RIGHT_HZ))
    assert min(left_1k, right_3k) > AUDIBLE_DBFS, "the station is not heard"
    assert left_1k - right_1k >= MIN_SEPARATION_DB
    assert right_3k - left_3k >= MIN_SEPARATION_DB


@pytest.mark.skip(reason="red: the FM radio is not implemented yet")
def test_8_2_api_020_left_and_right_are_apart() -> None:
    """[P1] E08-REQ-06"""
    with SdrLab(test_station=True) as app, Display(app) as display, Listener(app) as listener:
        open_radio(app, display)
        assert_stereo(next_sound(listener))
        display.wait_state(lambda state: state["radio"]["stereo_pilot"], seconds=2)


@pytest.mark.skip(reason="red: the FM radio is not implemented yet")
def test_8_2_api_021_the_sound_comes_in_real_time_without_a_gap() -> None:
    """[P1] E08-REQ-06"""
    with SdrLab(test_station=True) as app, Display(app) as display, Listener(app) as listener:
        open_radio(app, display)
        listener.read(seconds=5, count=PACKETS_PER_SECOND)
        packets = listener.read(seconds=5)
        assert len(packets) == pytest.approx(5 * PACKETS_PER_SECOND, abs=3)
        assert all(b.number == a.number + 1 for a, b in pairwise(packets))
        # A discontinuity between two packets would click: the tones stay pure over 5 s.
        sound = np.concatenate([packet.sound for packet in packets])
        turns = np.arange(len(sound)) / 48_000
        for channel, tone_hz in ((0, LEFT_HZ), (1, RIGHT_HZ)):
            tones = np.stack(
                [f(2 * np.pi * hz * turns) for hz in (LEFT_HZ, RIGHT_HZ) for f in (np.sin, np.cos)],
                axis=1,
            )
            heard = sound[:, channel] - sound[:, channel].mean()
            rest = heard - tones @ np.linalg.lstsq(tones, heard)[0]
            assert np.sqrt(np.mean(rest**2)) < 0.1 * np.sqrt(np.mean(heard**2)), tone_hz


# On both sides of the centre, near it and near the edge of the band.
@pytest.mark.parametrize("station_hz", [99_550_000, 98_700_000, 100_700_000])
@pytest.mark.skip(reason="red: the FM radio is not implemented yet")
def test_8_2_api_022_a_station_is_heard_anywhere_in_the_band(station_hz: int) -> None:
    """[P1] E08-REQ-06, E08-REQ-13"""
    with SdrLab(test_station=True) as app, Display(app) as display, Listener(app) as listener:
        app.command(f"station {station_hz}")
        open_radio(app, display)
        assert max(tone_dbfs(next_sound(listener), LEFT_HZ)) < AUDIBLE_DBFS, "wrong station"
        choose(app, display, station_hz)
        assert_stereo(next_sound(listener))
        assert settled(display)["center_frequency_hz"] == 99_700_000


@pytest.mark.skip(reason="red: the FM radio is not implemented yet")
def test_8_2_api_023_a_mono_station_gives_the_same_sound_on_both_sides() -> None:
    """[P1] E08-REQ-15"""
    with SdrLab(test_station=True) as app, Display(app) as display, Listener(app) as listener:
        open_radio(app, display)
        display.wait_state(lambda state: state["radio"]["stereo_pilot"], seconds=2)
        app.command("mono")
        display.wait_state(lambda state: not state["radio"]["stereo_pilot"], seconds=2)
        packets = next_sound(listener)
        assert min(tone_dbfs(packets, LEFT_HZ)) > AUDIBLE_DBFS
        for packet in packets:
            assert np.array_equal(packet.sound[:, 0], packet.sound[:, 1])
        app.command("stereo")
        display.wait_state(lambda state: state["radio"]["stereo_pilot"], seconds=2)
        assert_stereo(next_sound(listener))


@pytest.mark.skip(reason="red: the FM radio is not implemented yet")
def test_8_2_api_024_the_pilot_is_unknown_on_an_empty_frequency() -> None:
    """[P2] E08-REQ-15"""
    with SdrLab(test_station=True) as app, Display(app) as display:
        open_radio(app, display)
        display.wait_state(lambda state: state["radio"]["stereo_pilot"], seconds=2)
        choose(app, display, 100_500_000)
        display.read(seconds=1)
        for _ in range(20):  # noise must not light the lamp from time to time
            display.read(seconds=0.1)
            assert display.state["radio"]["stereo_pilot"] is False


@pytest.mark.skip(reason="red: the FM radio is not implemented yet")
def test_8_2_api_025_the_spectrum_stops_the_sound_and_keeps_the_band() -> None:
    """[P1] E08-REQ-08, E08-REQ-09"""
    with SdrLab(test_station=True) as app, Display(app) as display, Listener(app) as listener:
        app.command("station 105500000")
        open_radio(app, display)
        choose(app, display, 105_500_000)
        assert_stereo(next_sound(listener))
        before = settled(display)
        assert app.set_mode("spectrum")[0] == 200
        wait_mode(display, "spectrum")
        listener.read(seconds=0.5)  # what was already on its way
        assert listener.read(seconds=2) == []
        after = settled(display)
        for name in ("center_frequency_hz", "sample_rate_hz", "gain_db"):
            assert after[name] == before[name]
        assert after["center_frequency_hz"] == 105_200_000


@pytest.mark.skip(reason="red: the FM radio is not implemented yet")
def test_8_2_api_026_the_sound_returns_after_lost_samples() -> None:
    """[P1] E08-REQ-27"""
    # No multiple of the period of any tone: the signal is not continuous across the loss.
    lost = 240_777
    with SdrLab(test_station=True) as app, Display(app) as display, Listener(app) as listener:
        open_radio(app, display)
        assert_stereo(next_sound(listener))
        app.command(f"skip {lost}")
        packets = listener.read(seconds=3)
        display.wait_state(lambda state: state["lost_samples"] == lost, seconds=2)
        assert len(packets) >= 2.5 * PACKETS_PER_SECOND
        assert max(b.received_s - a.received_s for a, b in pairwise(packets)) < 0.5
        assert_stereo(packets[-PACKETS_PER_SECOND // 2 :])


@pytest.mark.skip(reason="red: the FM radio is not implemented yet")
def test_8_2_api_027_a_late_browser_loses_its_oldest_sound_alone() -> None:
    """[P1] E08-REQ-28"""
    with (
        SdrLab(test_station=True) as app,
        Display(app) as display,
        Listener(app) as active,
        Listener(app) as late,
        ThreadPoolExecutor(1) as pool,
    ):
        open_radio(app, display)
        before = late.read(seconds=5, count=PACKETS_PER_SECOND)
        heard = pool.submit(active.read, seconds=BLOCKED_S + 2)
        time.sleep(BLOCKED_S)
        resumed_s = time.monotonic()
        after = late.read(seconds=1)
        listened = heard.result()

    assert all(b.number == a.number + 1 for a, b in pairwise(listened)), "the other page lost sound"
    newest = max(packet.number for packet in listened if packet.received_s <= resumed_s)
    received = before[-1:] + after
    jumps = [i for i, (a, b) in enumerate(pairwise(received)) if b.number != a.number + 1]
    assert jumps, "nothing was dropped"
    # First the packets that had already left, then at most 0.5 s of waiting ones.
    assert jumps[0] <= MAX_UNCONFIRMED
    assert after[jumps[0]].number > newest - MAX_WAITING - 2
    assert len(jumps) == 1, "live again after the drop"


@pytest.mark.skip(reason="red: the FM radio is not implemented yet")
def test_8_2_api_028_a_failure_puts_the_pilot_out_until_the_station_returns() -> None:
    """[P1] E08-REQ-25, E08-REQ-26"""
    with SdrLab(test_station=True) as app, Display(app) as display, Listener(app) as listener:
        open_radio(app, display)
        display.wait_state(lambda state: state["radio"]["stereo_pilot"], seconds=2)
        app.command("unplug")
        display.wait_state(lambda state: state["source"]["error"] is not None, seconds=5)
        assert display.state["radio"]["stereo_pilot"] is False
        assert settled(display)["radio"]["stereo_pilot"] is False
        app.command("plug")
        display.wait_state(lambda state: state["radio"]["stereo_pilot"], seconds=10)
        assert_stereo(next_sound(listener))

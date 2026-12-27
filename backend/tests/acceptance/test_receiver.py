"""Story 2: the band and the gain change on command, up to saturation (E01-REQ-11 to 17)."""

import time

import numpy as np
import pytest

from harness import POINTS, Display, Line, SdrLab

SETTING_LIMIT_S = 1
ALERT_LIMIT_S = 2
START = {"center_frequency_hz": 100_000_000, "gain_db": 28.0}
POINT_HZ = 2_400_000 / POINTS
FALSE_SIGNAL_HZ = 99_100_000


def tune(app: SdrLab, display: Display, **settings: float) -> Line:
    """Send an accepted command. Return the first line that shows it, within the story's limit."""
    status, _ = app.tune(settings)
    assert status == 200
    return display.wait(
        lambda shown, line: (
            line.center_frequency_hz
            == settings.get("center_frequency_hz", line.center_frequency_hz)
            and shown.state["gain_db"] == settings.get("gain_db", shown.state["gain_db"])
        ),
        seconds=SETTING_LIMIT_S,
    )


def level_near(lines: list[Line], frequency_hz: float) -> float:
    """Mean level of the strongest of the three points around a frequency."""
    center = POINTS // 2 + round((frequency_hz - lines[0].center_frequency_hz) / POINT_HZ)
    return float(
        np.mean([line.levels_dbfs[center - 1 : center + 2] for line in lines], axis=0).max()
    )


def active(display: Display) -> dict:
    display.read(seconds=1.2)  # the state comes at least once per second
    return {name: display.state[name] for name in START}


def test_1_2_api_001_signals_keep_their_frequency_in_a_new_band() -> None:
    """[P1] E01-REQ-11, E01-REQ-15"""
    with SdrLab() as app, Display(app) as display:
        display.read(seconds=0.5)
        first = tune(app, display, center_frequency_hz=100_300_000)
        for line in [first, *display.read(seconds=1)]:
            assert line.center_frequency_hz == 100_300_000
            for frequency_hz, level in ((99_700_000, -60), (100_600_000, -40)):
                near = POINTS // 2 + round((frequency_hz - 100_300_000) / POINT_HZ)
                peak = near - 50 + int(np.argmax(line.levels_dbfs[near - 50 : near + 51]))
                assert line.frequency_hz(peak) == pytest.approx(frequency_hz, abs=POINT_HZ)
                assert line.levels_dbfs[peak] == pytest.approx(level, abs=2)


# 102 MHz: both carriers are just outside of the band, where a wrong simulator would fold them.
@pytest.mark.parametrize("center_frequency_hz", [102_000_000, 200_000_000])
def test_1_2_api_002_a_band_without_carrier_holds_only_noise(center_frequency_hz: int) -> None:
    """[P1] E01-REQ-13"""
    with SdrLab() as app, Display(app) as display:
        display.read(seconds=0.5)
        tune(app, display, center_frequency_hz=center_frequency_hz)
        for line in display.read(seconds=1):
            assert line.levels_dbfs.max() <= -80


def test_1_2_api_003_a_frequency_out_of_limits_is_refused() -> None:
    """[P1] E01-REQ-14"""
    with SdrLab() as app, Display(app) as display:
        display.read(seconds=0.5)
        for frequency_hz in (23_999_000, 1_766_001_000, -5_000_000):
            status, answer = app.tune({"center_frequency_hz": frequency_hz, "gain_db": 40})
            assert (status, answer["code"]) == (422, "frequency_out_of_range")
            assert answer["message"] == "Hors limites : la SDR couvre 24 à 1766 MHz."
        assert active(display) == START
        for frequency_hz in (24_000_000, 1_766_000_000):
            tune(app, display, center_frequency_hz=frequency_hz)


def test_1_2_api_004_the_gain_moves_carriers_and_noise_together() -> None:
    """[P1] E01-REQ-15"""
    with SdrLab() as app, Display(app) as display:
        before = display.read(seconds=1)
        tune(app, display, gain_db=40)
        after = display.read(seconds=1)
        assert display.state["gain_db"] == 40
    assert level_near(after, 100_600_000) == pytest.approx(-28, abs=2)
    assert level_near(after, 99_700_000) == pytest.approx(-48, abs=2)
    noise = [float(np.median([line.levels_dbfs for line in lines])) for lines in (before, after)]
    assert noise[1] - noise[0] == pytest.approx(12, abs=2)


def test_1_2_api_005_an_invalid_command_changes_nothing() -> None:
    """[P1] E01-REQ-15, contract"""
    refused = [
        *[({"gain_db": gain, "center_frequency_hz": 200_000_000}, "gain_not_supported")
          for gain in (41, 82, -2)],
        *[(body, "invalid_command")
          for body in ({"gain_db": "40"}, {"gain_db": True}, {"gain_db": None},
                       {"center_frequency_hz": 200_000_000.5}, {"center_frequency_hz": "200000000"},
                       {"gain_db": 40, "volume": 3}, {}, b"not json", b"[]")],
    ]  # fmt: skip
    with SdrLab() as app, Display(app) as display:
        display.read(seconds=0.5)
        for body, code in refused:
            status, answer = app.tune(body)
            assert (status, answer.get("code")) == (422, code), body
            assert answer["message"]
        assert active(display) == START


def test_1_2_api_006_no_alert_and_no_false_signal_below_saturation() -> None:
    """[P1] E01-REQ-16, E01-REQ-17"""
    with SdrLab() as app, Display(app) as display:
        display.read(seconds=0.5)
        tune(app, display, gain_db=64)
        lines = []
        for _ in range(4):
            lines += display.read(seconds=0.5)
            assert display.state["saturated"] is False
    noise = float(np.median([line.levels_dbfs for line in lines]))
    assert level_near(lines, FALSE_SIGNAL_HZ) < noise + 6


def test_1_2_api_007_saturation_and_false_signals_come_and_go_with_the_gain() -> None:
    """[P1] E01-REQ-16, E01-REQ-17"""
    with SdrLab() as app, Display(app) as display:
        display.read(seconds=0.5)
        assert display.state["saturated"] is False
        assert app.tune({"gain_db": 72})[0] == 200
        display.wait(
            lambda shown, line: (
                shown.state["saturated"] and level_near([line], FALSE_SIGNAL_HZ) > -40
            ),
            seconds=ALERT_LIMIT_S,
        )
        for line in display.read(seconds=1):
            assert level_near([line], FALSE_SIGNAL_HZ) > -40
        assert display.state["saturated"] is True

        assert app.tune({"gain_db": 28})[0] == 200
        display.wait(
            lambda shown, line: (
                not shown.state["saturated"] and level_near([line], FALSE_SIGNAL_HZ) <= -80
            ),
            seconds=ALERT_LIMIT_S,
        )
        for line in display.read(seconds=1):
            assert level_near([line], FALSE_SIGNAL_HZ) <= -80
        assert display.state["saturated"] is False


def test_1_2_api_008_the_alert_starts_at_one_percent_of_raw_samples() -> None:
    """[P1] E01-REQ-17, AD-5"""
    with SdrLab(test_source=True) as app, Display(app) as display:
        app.command("clip 0.005")
        display.read(seconds=2.5)
        assert display.state["saturated"] is False
        app.command("clip 0.02")
        display.wait(lambda shown, _: shown.state["saturated"], seconds=ALERT_LIMIT_S)
        app.command("clip 0")
        display.wait(lambda shown, _: not shown.state["saturated"], seconds=ALERT_LIMIT_S)


def test_1_2_api_009_a_command_from_a_stranger_is_refused() -> None:
    """[P1] E01-REQ-08"""
    stranger = "evil.example:8000"
    command = {"center_frequency_hz": 200_000_000, "gain_db": 40}
    with SdrLab() as app, Display(app) as display:
        display.read(seconds=0.5)
        assert app.tune(command, host=stranger)[1]["code"] == "host_not_allowed"
        assert app.tune(command, origin=f"http://{stranger}")[1]["code"] == "origin_not_allowed"
        assert active(display) == START


def test_1_2_api_010_changing_settings_is_neither_an_interruption_nor_a_loss() -> None:
    """[P1] story limits"""
    with SdrLab() as app, Display(app) as display:
        numbers = [line.number for line in display.read(seconds=0.5)]
        for i in range(10):
            command = {
                "center_frequency_hz": 100_000_000 + 100_000 * (i % 3),
                "gain_db": 28 + 2 * i,
            }
            assert app.tune(command)[0] == 200
            numbers += [line.number for line in display.read(seconds=0.3)]
        time.sleep(0.2)
        events = {entry["event"] for entry in app.journal()}
    assert events == {"app_started", "display_opened"}
    assert numbers == list(range(numbers[0], numbers[0] + len(numbers)))


def test_1_2_api_011_the_state_carries_the_limits_of_the_source() -> None:
    """[P1] AD-3"""
    with SdrLab() as app, Display(app) as display:
        display.read(seconds=0.5)
        limits = display.state["limits"]
    assert limits == {
        "min_center_frequency_hz": 24_000_000,
        "max_center_frequency_hz": 1_766_000_000,
        "gains_db": list(range(0, 81, 2)),
    }

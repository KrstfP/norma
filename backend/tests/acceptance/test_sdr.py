"""Epic 2, story 1: the FM band received by the SDR, on a simulated driver (E02-REQ-01 to 15)."""

import time

import numpy as np
import pytest

from harness import LINES_PER_SECOND, POINTS, Display, Line, SdrLab

SETTING_LIMIT_S = 1
ALERT_LIMIT_S = 2
START_HZ = 100_000_000
POINT_HZ = 2_400_000 / POINTS
CARRIER_HZ = 100_300_000
CARRIER_DBFS = -50  # with a gain of 0 dB
MARKER_OFFSET_HZ = -900_000  # samples taken while a setting changes
# The noise of the simulated driver is near -75 dBFS at each point.
QUIET_DBFS = -65
MIN_MHZ, MAX_MHZ = 22, 1100


def tune(app: SdrLab, display: Display, **settings: float) -> Line:
    """Send an accepted command. Return the first line that shows it, within the story's limit."""
    status, _ = app.tune(settings)
    assert status == 200
    return display.wait(
        lambda _, line: all(
            getattr(line, name) == pytest.approx(value) for name, value in settings.items()
        ),
        seconds=SETTING_LIMIT_S,
    )


def level_near(line: Line, frequency_hz: float) -> float:
    center = POINTS // 2 + round((frequency_hz - line.center_frequency_hz) / POINT_HZ)
    return float(line.levels_dbfs[center - 1 : center + 2].max())


def peak_hz(line: Line) -> float:
    return line.frequency_hz(int(np.argmax(line.levels_dbfs)))


def settings_shown(display: Display) -> tuple[int, float]:
    display.read(seconds=1.2)  # the state comes at least once per second
    return display.state["center_frequency_hz"], display.state["gain_db"]


def journal_losses(app: SdrLab) -> int:
    return sum(entry["count"] for entry in app.journal("samples_lost"))


def test_2_1_api_001_the_fm_band_is_received_from_the_start_with_the_lowest_gain() -> None:
    """[P1] E02-REQ-01, E02-REQ-03, E02-REQ-04"""
    with SdrLab(test_dongle=True) as app, Display(app) as display:
        lines = display.read(seconds=2)
        assert app.dongle("set") == [("center_frequency_hz", START_HZ), ("gain_db", 0.0)]
        assert [entry["source"] for entry in app.journal("app_started")] == ["rtlsdr"]
    assert display.state["source"] == {"kind": "rtlsdr", "error": None}
    assert display.state["center_frequency_hz"] == START_HZ
    assert display.state["gain_db"] == 0
    assert len(lines) == pytest.approx(2 * LINES_PER_SECOND, abs=5)
    for line in lines:
        assert line.frequency_hz(0) == 98_800_000
        assert line.frequency_hz(POINTS) == 101_200_000
        assert line.gain_db == 0


@pytest.mark.parametrize("frequency_hz", [98_850_400, 99_999_000, 100_600_000, 101_150_700])
def test_2_1_api_002_a_carrier_is_shown_at_its_frequency(frequency_hz: int) -> None:
    """[P1] E02-REQ-02: within one point of the spectrum"""
    with SdrLab(test_dongle=True) as app, Display(app) as display:
        app.command(f"carrier {frequency_hz}")
        display.read(seconds=0.5)
        for line in display.read(seconds=1):
            assert peak_hz(line) == pytest.approx(frequency_hz, abs=POINT_HZ)
            assert level_near(line, frequency_hz) == pytest.approx(CARRIER_DBFS, abs=2)


def test_2_1_api_003_one_percent_of_losses_during_60_s_is_counted() -> None:
    """[P1] E02-REQ-06: the total shown and the journal, within 10 % of the real loss"""
    with SdrLab(test_dongle=True) as app, Display(app) as display:
        display.read(seconds=3)
        assert display.state["lost_samples"] == 0
        app.command("drop 0.01")
        display.read(seconds=60)
        app.command("drop 0")
        display.read(seconds=6)  # a loss is announced at most 4 s later
        real = app.dongle("lost")[-1]
        assert real == pytest.approx(0.01 * 60 * 2_400_000, rel=0.2), "the driver did lose 1 %"
        assert display.state["lost_samples"] == pytest.approx(real, rel=0.1)
        assert journal_losses(app) == pytest.approx(real, rel=0.1)


def test_2_1_api_004_a_late_delivery_that_is_caught_up_is_not_a_loss() -> None:
    """[P1] E02-REQ-06"""
    with SdrLab(test_dongle=True) as app, Display(app) as display:
        for _ in range(4):
            display.read(seconds=1)
            app.command("hold 0.35")  # the buffers of librtlsdr hold about 0.4 s
        display.read(seconds=1)
        app.command("lag 0.35")  # late for a whole second, then on time again
        display.read(seconds=1)
        app.command("lag 0")
        display.read(seconds=6)  # a loss is announced at most 4 s later
        assert app.dongle("lost") == []
        assert display.state["lost_samples"] == 0
        assert journal_losses(app) == 0


def test_2_1_api_005_a_new_band_tunes_the_sdr_and_keeps_the_station_in_place() -> None:
    """[P1] E02-REQ-09, E02-REQ-12"""
    with SdrLab(test_dongle=True) as app, Display(app) as display:
        display.read(seconds=0.5)
        for center_hz in (101_300_000, 99_412_345, MIN_MHZ * 1_000_000, MAX_MHZ * 1_000_000):
            tune(app, display, center_frequency_hz=center_hz)
            assert app.dongle("set")[-1] == ("center_frequency_hz", center_hz)
            assert settings_shown(display) == (center_hz, 0)
        for center_hz in (101_300_000, 99_412_345):
            first = tune(app, display, center_frequency_hz=center_hz)
            for line in [first, *display.read(seconds=0.5)]:
                assert peak_hz(line) == pytest.approx(CARRIER_HZ, abs=POINT_HZ)


def test_2_1_api_006_a_frequency_just_out_of_the_limits_of_the_sdr_is_refused() -> None:
    """[P1] E02-REQ-10"""
    with SdrLab(test_dongle=True) as app, Display(app) as display:
        display.read(seconds=0.5)
        sent = app.dongle("set")
        for frequency_hz in (MIN_MHZ * 1_000_000 - 1, MAX_MHZ * 1_000_000 + 1):
            status, answer = app.tune({"center_frequency_hz": frequency_hz})
            assert (status, answer["code"]) == (422, "frequency_out_of_range")
            assert answer["message"] == "Hors limites : la SDR couvre 22 à 1100 MHz."
        assert settings_shown(display) == (START_HZ, 0)
        assert app.dongle("set") == sent, "nothing reaches the SDR"


def test_2_1_api_007_the_gain_is_one_of_those_of_the_sdr() -> None:
    """[P1] E02-REQ-11, E02-REQ-12"""
    with SdrLab(test_dongle=True) as app, Display(app) as display:
        display.read(seconds=0.5)
        gains_db = display.state["limits"]["gains_db"]
        assert (len(gains_db), gains_db[0], gains_db[-1]) == (29, 0, 49.6)
        for gain_db in (0.9, 19.7, 40.2):
            line = tune(app, display, gain_db=gain_db)
            assert app.dongle("set")[-1] == ("gain_db", gain_db)
            assert settings_shown(display) == (START_HZ, gain_db)
            assert level_near(line, CARRIER_HZ) == pytest.approx(CARRIER_DBFS + gain_db, abs=2)
        sent = app.dongle("set")
        status, answer = app.tune({"gain_db": 20})
        assert (status, answer["code"]) == (422, "gain_not_supported")
        assert app.dongle("set") == sent


def test_2_1_api_008_the_frequency_shown_is_the_active_one_not_the_one_asked() -> None:
    """[P1] E02-REQ-12, AD-6"""
    with SdrLab(test_dongle=True) as app, Display(app) as display:
        app.command("step 5000")
        display.read(seconds=0.5)
        assert app.tune({"center_frequency_hz": 101_001_800})[0] == 200
        assert settings_shown(display) == (101_000_000, 0)
        for line in display.read(seconds=0.5):
            assert line.center_frequency_hz == 101_000_000
            assert peak_hz(line) == pytest.approx(CARRIER_HZ, abs=POINT_HZ)


def test_2_1_api_009_no_line_mixes_two_settings_even_with_samples_still_waiting() -> None:
    """[P1] E02-REQ-13"""
    changes = [
        {"center_frequency_hz": 101_000_000},
        {"gain_db": 40.2},
        {"center_frequency_hz": 99_600_000},
        {"gain_db": 0},
        {"center_frequency_hz": START_HZ, "gain_db": 40.2},
        {"gain_db": 0},
    ]
    with SdrLab(test_dongle=True) as app, Display(app) as display:
        lines = display.read(seconds=1)
        for change in changes:
            app.command("hold 0.3")
            time.sleep(0.15)  # samples with the former settings wait in the driver
            assert app.tune(change)[0] == 200
            lines += display.read(seconds=1)
            for name, value in change.items():
                assert getattr(lines[-1], name) == pytest.approx(value)
        lines += display.read(seconds=5)  # a loss is announced at most 4 s later
        assert app.dongle("lost") == []
        assert display.state["lost_samples"] == 0
        assert journal_losses(app) == 0
    for line in lines:
        assert level_near(line, line.center_frequency_hz + MARKER_OFFSET_HZ) < QUIET_DBFS
        assert level_near(line, CARRIER_HZ) == pytest.approx(CARRIER_DBFS + line.gain_db, abs=2)
        # A station received with another band would be a second peak.
        far = np.abs(line.frequency_hz(np.arange(POINTS)) - CARRIER_HZ) > 10 * POINT_HZ
        assert line.levels_dbfs[far].max() < QUIET_DBFS


@pytest.mark.parametrize("command", [{"center_frequency_hz": 101_300_000}, {"gain_db": 40.2}])
def test_2_1_api_010_a_setting_refused_by_the_sdr_keeps_the_former_one(command: dict) -> None:
    """[P1] E02-REQ-14"""
    message = '<LIBUSB_ERROR_PIPE (-9)>: "Pipe error" é'
    with SdrLab(test_dongle=True) as app, Display(app) as display:
        display.read(seconds=0.5)
        tune(app, display, center_frequency_hz=100_500_000)
        tune(app, display, gain_db=19.7)
        app.command(f"refuse {message}")
        time.sleep(0.2)
        assert app.tune(command) == (422, {"code": "setting_refused", "message": message})
        assert settings_shown(display) == (100_500_000, 19.7)
        lines = display.read(seconds=0.5)
        assert lines, "the reception goes on"
        for line in lines:
            assert (line.center_frequency_hz, line.gain_db) == (100_500_000, pytest.approx(19.7))
            assert level_near(line, line.center_frequency_hz + MARKER_OFFSET_HZ) < QUIET_DBFS
            assert level_near(line, CARRIER_HZ) == pytest.approx(CARRIER_DBFS + 19.7, abs=2)
        tune(app, display, **command)  # the next one is accepted


def test_2_1_api_011_the_alert_starts_at_one_percent_of_the_raw_samples_of_the_sdr() -> None:
    """[P1] E02-REQ-15"""
    with SdrLab(test_dongle=True) as app, Display(app) as display:
        app.command("clip 0.005")
        display.read(seconds=2.5)
        assert display.state["saturated"] is False
        app.command("clip 0.02")
        display.wait(lambda shown, _: shown.state["saturated"], seconds=ALERT_LIMIT_S)
        app.command("clip 0")
        display.wait(lambda shown, _: not shown.state["saturated"], seconds=ALERT_LIMIT_S)


def test_2_1_api_012_the_fallback_rate_gives_right_frequencies() -> None:
    """[P2] E02-REQ-08: the reduced trial on the Raspberry Pi needs 1 MS/s"""
    rate = 1_000_000
    with SdrLab(test_dongle=True, sample_rate_hz=rate) as app, Display(app) as display:
        display.read(seconds=0.5)
        lines = display.read(seconds=2)
        assert display.state["sample_rate_hz"] == rate
        assert display.state["lost_samples"] == 0
    assert len(lines) == pytest.approx(2 * LINES_PER_SECOND, abs=5)
    for line in lines:
        assert line.sample_rate_hz == rate
        assert peak_hz(line) == pytest.approx(CARRIER_HZ, abs=rate / POINTS)

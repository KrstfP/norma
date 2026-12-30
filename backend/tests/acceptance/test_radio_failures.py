"""Epic 8, story 2: the SDR fails while the radio plays, then comes back, on a simulated driver."""

import pytest

from harness import Display, Listener, SdrLab
from test_radio_commands import DRIVER_MESSAGE, choose, open_radio, settled

FAILURE_LIMIT_S = 5
RETURN_LIMIT_S = 10
STATION_HZ = 105_500_000


@pytest.mark.parametrize(
    ("command", "error"),
    [
        ("unplug", {"code": "absent", "message": "SDR not found"}),
        (f"fail {DRIVER_MESSAGE}", {"code": "failed", "message": DRIVER_MESSAGE}),
    ],
)
@pytest.mark.skip(reason="red: the FM radio is not implemented yet")
def test_8_2_api_030_the_station_returns_with_the_sdr(command: str, error: dict) -> None:
    """[P1] E08-REQ-22, E08-REQ-26"""
    with SdrLab(test_dongle=True) as app, Display(app) as display, Listener(app) as listener:
        open_radio(app, display)
        choose(app, display, STATION_HZ)
        assert len(listener.read(seconds=5, count=20)) == 20

        app.command(command)
        display.wait_state(lambda s: s["source"]["error"] is not None, seconds=FAILURE_LIMIT_S)
        assert display.state["source"]["error"] == error
        listener.read(seconds=0.5)  # what was already on its way
        assert listener.read(seconds=2) == []
        assert settled(display)["mode"] == "fm_radio"
        assert display.state["radio"]["station_frequency_hz"] == STATION_HZ
        assert display.state["radio"]["stereo_pilot"] is False

        app.command("plug")
        assert len(listener.read(seconds=RETURN_LIMIT_S, count=20)) == 20
        assert settled(display)["source"]["error"] is None
        assert display.state["mode"] == "fm_radio"
        assert display.state["radio"]["station_frequency_hz"] == STATION_HZ
        assert display.state["center_frequency_hz"] == STATION_HZ - 300_000
        assert app.running


@pytest.mark.skip(reason="red: the FM radio is not implemented yet")
def test_8_2_api_031_commands_while_the_sdr_is_missing() -> None:
    """[P1] E08-REQ-08, E08-REQ-24"""
    with SdrLab(test_dongle=True) as app, Display(app) as display:
        open_radio(app, display)
        choose(app, display, STATION_HZ)
        app.command("unplug")
        display.wait_state(lambda s: s["source"]["error"] is not None, seconds=FAILURE_LIMIT_S)

        status, answer = app.set_station(98_500_000)
        assert (status, answer["code"]) == (503, "source_unavailable")
        assert settled(display)["radio"]["station_frequency_hz"] == STATION_HZ
        assert app.set_mode("fm_radio") == (200, {"mode": "fm_radio"})
        assert app.set_mode("spectrum") == (200, {"mode": "spectrum"})
        assert (settled(display)["mode"], display.state["radio"]) == ("spectrum", None)


@pytest.mark.skip(reason="red: the FM radio is not implemented yet")
def test_8_2_api_032_a_refused_station_keeps_the_former_one() -> None:
    """[P1] E08-REQ-12, E08-REQ-13"""
    with SdrLab(test_dongle=True) as app, Display(app) as display:
        open_radio(app, display)
        choose(app, display, 98_500_000)
        before = settled(display)
        app.command(f"refuse {DRIVER_MESSAGE}")
        display.read(seconds=0.5)
        assert app.set_station(STATION_HZ) == (
            422,
            {"code": "setting_refused", "message": DRIVER_MESSAGE},
        )
        after = settled(display)
        for name in ("mode", "radio", "center_frequency_hz", "gain_db"):
            assert after[name] == before[name]

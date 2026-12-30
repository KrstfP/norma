"""Epic 8, story 2: the mode, the station and their refusals, seen from the network.

The sound is in test_radio_sound.py and the failures of the SDR in test_radio_failures.py.
"""

import pytest

from harness import Display, Listener, SdrLab

SETTING_LIMIT_S = 1
START_STATION_HZ = 100_000_000
HALF_BAND_HZ = 1_200_000
# Awkward on purpose: it must come out of the application as it went in.
DRIVER_MESSAGE = '<LIBUSB_ERROR_PIPE (-9)>: "Pipe error" é & 100 %'
RATE_MESSAGE = (
    "La radio FM demande un débit multiple de 240 000 échantillons par seconde, au moins 1 200 000."
)


def station_of(state: dict) -> int | None:
    return state["radio"] and state["radio"]["station_frequency_hz"]


def wait_mode(display: Display, mode: str) -> None:
    display.wait_state(lambda state: state.get("mode") == mode, seconds=SETTING_LIMIT_S)


def wait_station(display: Display, frequency_hz: int) -> None:
    display.wait_state(lambda state: station_of(state) == frequency_hz, seconds=SETTING_LIMIT_S)


def choose(app: SdrLab, display: Display, frequency_hz: int) -> None:
    assert app.set_station(frequency_hz) == (200, {"frequency_hz": frequency_hz})
    wait_station(display, frequency_hz)


def open_radio(app: SdrLab, display: Display) -> None:
    display.read(seconds=5, count=3)  # the source works
    assert app.set_mode("fm_radio") == (200, {"mode": "fm_radio"})
    wait_mode(display, "fm_radio")


def settled(display: Display) -> dict:
    """Return a state that no earlier command can change any more."""
    display.read(seconds=1.2)  # the state comes at least once per second
    return display.state


@pytest.mark.skip(reason="red: the FM radio is not implemented yet")
def test_8_2_api_001_the_application_starts_with_the_spectrum() -> None:
    """[P1] E08-REQ-05, limit of the story"""
    with SdrLab() as app, Display(app) as display:
        display.read(seconds=5, count=3)
        assert (display.state["mode"], display.state["radio"]) == ("spectrum", None)


@pytest.mark.skip(reason="red: the FM radio is not implemented yet")
def test_8_2_api_002_the_radio_opens_on_the_last_station() -> None:
    """[P1] E08-REQ-05"""
    with SdrLab(test_station=True) as app, Display(app) as display:
        open_radio(app, display)
        assert station_of(display.state) == START_STATION_HZ
        choose(app, display, 105_500_000)
        assert app.set_mode("spectrum") == (200, {"mode": "spectrum"})
        wait_mode(display, "spectrum")
        assert display.state["radio"] is None
        assert app.set_mode("fm_radio")[0] == 200
        wait_mode(display, "fm_radio")
        assert station_of(display.state) == 105_500_000


@pytest.mark.skip(reason="red: the FM radio is not implemented yet")
def test_8_2_api_003_every_page_follows_the_mode() -> None:
    """[P1] E08-REQ-07"""
    with SdrLab(test_station=True) as app, Display(app) as first, Display(app) as second:
        for mode in ("fm_radio", "spectrum"):
            first.read(seconds=5, count=3)
            assert app.set_mode(mode)[0] == 200
            for display in (first, second):
                wait_mode(display, mode)


@pytest.mark.skip(reason="red: the FM radio is not implemented yet")
def test_8_2_api_004_asking_for_the_active_mode_changes_nothing() -> None:
    """[P2] E08-REQ-07"""
    with SdrLab(test_station=True) as app, Display(app) as display:
        assert app.set_mode("spectrum") == (200, {"mode": "spectrum"})
        open_radio(app, display)
        choose(app, display, 98_500_000)
        before = settled(display)
        assert app.set_mode("fm_radio") == (200, {"mode": "fm_radio"})
        assert settled(display) == before


@pytest.mark.skip(reason="red: the FM radio is not implemented yet")
def test_8_2_api_005_the_radio_is_refused_without_sdr() -> None:
    """[P1] E08-REQ-10"""
    with SdrLab(test_dongle=True, dongle_command="unplug") as app, Display(app) as display:
        display.wait_state(lambda state: state["source"]["error"] is not None, seconds=5)
        status, answer = app.set_mode("fm_radio")
        assert (status, answer["code"]) == (503, "source_unavailable")
        assert answer["message"]
        assert (settled(display)["mode"], display.state["radio"]) == ("spectrum", None)


@pytest.mark.skip(reason="red: the FM radio is not implemented yet")
def test_8_2_api_006_the_radio_is_refused_when_the_sdr_refuses_the_band() -> None:
    """[P1] E08-REQ-10"""
    with SdrLab(test_dongle=True) as app, Display(app) as display:
        display.read(seconds=5, count=3)
        band = display.state["center_frequency_hz"]
        # 100 MHz is the station and the centre: the band has to move, so the driver is asked.
        app.command(f"refuse {DRIVER_MESSAGE}")
        display.read(seconds=0.5)
        assert app.set_mode("fm_radio") == (
            422,
            {"code": "setting_refused", "message": DRIVER_MESSAGE},
        )
        assert (settled(display)["mode"], display.state["radio"]) == ("spectrum", None)
        assert display.state["center_frequency_hz"] == band


# 2 048 000 is no multiple of 240 000 ; 960 000 is one, but its band is too narrow.
@pytest.mark.parametrize("sample_rate_hz", [2_048_000, 960_000])
@pytest.mark.skip(reason="red: the FM radio is not implemented yet")
def test_8_2_api_007_the_radio_is_refused_at_another_sample_rate(sample_rate_hz: int) -> None:
    """[P1] E08-REQ-10, AD-15"""
    with (
        SdrLab(test_dongle=True, sample_rate_hz=sample_rate_hz) as app,
        Display(app) as display,
    ):
        display.read(seconds=5, count=3)
        assert app.set_mode("fm_radio") == (
            409,
            {"code": "sample_rate_not_supported", "message": RATE_MESSAGE},
        )
        assert settled(display)["mode"] == "spectrum"


@pytest.mark.skip(reason="red: the FM radio is not implemented yet")
def test_8_2_api_008_a_station_out_of_the_fm_band_is_refused() -> None:
    """[P1] E08-REQ-12"""
    with SdrLab(test_station=True) as app, Display(app) as display:
        open_radio(app, display)
        choose(app, display, 98_500_000)
        before = settled(display)
        for frequency_hz in (87_400_000, 87_499_999, 108_000_001, 108_100_000):
            assert app.set_station(frequency_hz) == (
                422,
                {
                    "code": "frequency_out_of_range",
                    "message": "Une station FM va de 87,5 à 108 MHz.",
                },
            )
        assert settled(display) == before
        for frequency_hz in (87_500_000, 108_000_000):
            choose(app, display, frequency_hz)


@pytest.mark.parametrize(
    ("distance_hz", "moves"),
    [
        (150_000, False),
        (-150_000, False),
        (HALF_BAND_HZ - 200_000, False),
        (200_000 - HALF_BAND_HZ, False),
        (0, True),
        (149_999, True),
        (-149_999, True),
        (HALF_BAND_HZ - 199_999, True),
        (199_999 - HALF_BAND_HZ, True),
        (3_000_000, True),
    ],
)
@pytest.mark.skip(reason="red: the FM radio is not implemented yet")
def test_8_2_api_009_the_band_moves_only_when_the_station_needs_it(
    distance_hz: int, moves: bool
) -> None:
    """[P1] E08-REQ-13, AD-17"""
    station_hz = 98_000_000
    band_hz = station_hz - distance_hz
    with SdrLab(test_station=True) as app, Display(app) as display:
        display.read(seconds=5, count=3)
        # The first station, 100 MHz, keeps this band only when it respects the distances too.
        # So the station under test is chosen first, and the band is set from the spectrum.
        open_radio(app, display)
        choose(app, display, station_hz)
        assert app.set_mode("spectrum")[0] == 200
        wait_mode(display, "spectrum")
        assert app.tune({"center_frequency_hz": band_hz})[0] == 200
        display.wait(lambda _, line: line.center_frequency_hz == band_hz, seconds=SETTING_LIMIT_S)
        assert app.set_mode("fm_radio")[0] == 200
        wait_mode(display, "fm_radio")
        expected_hz = station_hz - 300_000 if moves else band_hz
        assert settled(display)["center_frequency_hz"] == expected_hz


@pytest.mark.skip(reason="red: the FM radio is not implemented yet")
def test_8_2_api_010_a_new_station_in_the_band_keeps_it() -> None:
    """[P1] E08-REQ-13"""
    with SdrLab(test_station=True) as app, Display(app) as display:
        open_radio(app, display)
        assert settled(display)["center_frequency_hz"] == START_STATION_HZ - 300_000
        # 99.7 MHz is the centre: 100.7 MHz is 200 kHz from the edge, 100.8 MHz is too close.
        choose(app, display, 100_700_000)
        assert settled(display)["center_frequency_hz"] == 99_700_000
        choose(app, display, 100_800_000)
        assert settled(display)["center_frequency_hz"] == 100_500_000


@pytest.mark.skip(reason="red: the FM radio is not implemented yet")
def test_8_2_api_011_the_radio_chooses_the_band_alone() -> None:
    """[P1] INV-2"""
    with SdrLab(test_station=True) as app, Display(app) as display:
        open_radio(app, display)
        before = settled(display)
        for body in (
            {"center_frequency_hz": 101_000_000},
            {"center_frequency_hz": 101_000_000, "gain_db": 9.0},
        ):
            assert app.tune(body) == (
                409,
                {"code": "wrong_mode", "message": "En mode radio, choisis une station."},
            )
        assert settled(display) == before


@pytest.mark.skip(reason="red: the FM radio is not implemented yet")
def test_8_2_api_012_a_station_needs_the_radio() -> None:
    """[P1] INV-2"""
    with SdrLab(test_station=True) as app, Display(app) as display:
        display.read(seconds=5, count=3)
        before = settled(display)
        assert app.set_station(105_500_000) == (
            409,
            {
                "code": "wrong_mode",
                "message": "Ouvre l'onglet Radio pour choisir une station.",
            },
        )
        assert settled(display) == before


@pytest.mark.skip(reason="red: the FM radio is not implemented yet")
def test_8_2_api_013_the_radio_applies_a_gain_of_the_sdr() -> None:
    """[P1] E08-REQ-20"""
    with SdrLab(test_dongle=True) as app, Display(app) as display:
        open_radio(app, display)
        assert app.tune({"gain_db": 28.0})[0] == 200
        display.wait_state(lambda state: state["gain_db"] == 28.0, seconds=SETTING_LIMIT_S)
        assert app.dongle("set")[-1] == ("gain_db", 28.0)
        status, answer = app.tune({"gain_db": 28.1})
        assert (status, answer["code"]) == (422, "gain_not_supported")
        assert settled(display)["gain_db"] == 28.0
        assert display.state["mode"] == "fm_radio"


@pytest.mark.skip(reason="red: the FM radio is not implemented yet")
def test_8_2_api_014_a_malformed_command_is_refused() -> None:
    """[P2] E08-REQ-10, E08-REQ-12"""
    with SdrLab(test_station=True) as app, Display(app) as display:
        open_radio(app, display)
        before = settled(display)
        bodies = {
            "/api/mode": [
                b"",
                b"{",
                {},
                {"mode": "am"},
                {"mode": None},
                {"mode": "spectrum", "x": 1},
            ],
            "/api/radio/station": [
                b"",
                b"{",
                {},
                {"frequency_hz": "98500000"},
                {"frequency_hz": 98_500_000.0},
                {"frequency_hz": None},
                {"frequency_hz": 98_500_000, "x": 1},
            ],
        }
        for path, wrong in bodies.items():
            for body in wrong:
                status, answer = app.put(path, body)
                assert (status, answer["code"]) == (422, "invalid_command"), (path, body)
        assert settled(display) == before


AUDIO_PATH = "/ws/audio"
STRANGER = "evil.example:8000"


@pytest.mark.skip(reason="red: the FM radio is not implemented yet")
def test_8_2_api_015_the_sound_goes_only_to_known_origins() -> None:
    """[P1] INV-7"""
    with SdrLab(test_station=True) as app:
        known = f"http://{app.host}"
        # The positive control: without it, a path that does not exist would pass this test.
        assert app.request(AUDIO_PATH, origin=known, websocket=True)[0] == 101
        for wrong in (
            {"origin": f"http://{STRANGER}"},
            {},
            {"origin": known, "host": STRANGER},
        ):
            assert app.request(AUDIO_PATH, websocket=True, **wrong)[0] == 403, wrong


@pytest.mark.skip(reason="red: the FM radio is not implemented yet")
def test_8_2_api_016_no_sound_without_the_radio() -> None:
    """[P1] E08-REQ-08"""
    with SdrLab(test_station=True) as app, Listener(app) as listener:
        assert listener.read(seconds=2) == []

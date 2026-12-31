"""Epic 8, story 3: the name and the text of the station (RDS), seen from the network.

The station sends 11.4 groups per second. Its name takes 0.7 s, or 0.4 s without text, and a text of
64 characters takes 3.7 s; each part must come twice. The limits below only stop a test: no
requirement gives a delay.
"""

from collections.abc import Sequence

import pytest

from harness import Display, Listener, SdrLab
from test_radio_commands import START_STATION_HZ, choose, open_radio, settled, station_of, wait_mode
from test_radio_failures import DRIVER_MESSAGE, FAILURE_LIMIT_S, RETURN_LIMIT_S
from test_radio_sound import assert_stereo, next_sound

NAME_LIMIT_S = 10
TEXT_LIMIT_S = 20
NAME = "SDR LAB"
OTHER_NAME = "EN JAZZ"
TEXT = "Les tests de SDR Lab envoient ce texte de 64 caracteres, entier."
OTHER_TEXT = "Voici un second message, aussi long, dont chaque partie differe!"
SHORT_TEXT = "Bonjour a tous\r"
RED = pytest.mark.skip(reason="red: the RDS is not implemented yet")

Rds = tuple[str | None, str | None]


def rds_of(state: dict) -> Rds:
    """Return the name and the text of the station."""
    return state["radio"]["rds"]["name"], state["radio"]["rds"]["text"]


def wait_rds(display: Display, name: str | None, text: str | None, *, seconds: float) -> None:
    display.wait_state(lambda state: rds_of(state) == (name, text), seconds=seconds)


def watch(display: Display, seconds: float) -> list[Rds]:
    """Return the name and the text of every state of the next `seconds`."""
    first = len(display.states)
    display.read(seconds=seconds)
    return [rds_of(state) for state in display.states[first:]]


def successive(values: Sequence[Rds | str | None]) -> list[Rds | str | None]:
    """Return the values without their immediate repetitions."""
    return [value for i, value in enumerate(values) if i == 0 or value != values[i - 1]]


@RED
@pytest.mark.parametrize("sound", ["stereo", "mono"])
def test_8_3_api_001_the_station_gives_its_name(sound: str) -> None:
    """[P1] E08-REQ-29"""
    with SdrLab(test_station=True) as app, Display(app) as display, Listener(app) as listener:
        app.command(sound)
        app.broadcast_rds(name=NAME)
        open_radio(app, display)
        wait_rds(display, NAME, None, seconds=NAME_LIMIT_S)
        assert set(map(rds_of, (s for s in display.states if s["radio"]))) == {
            (None, None),
            (NAME, None),
        }
        if sound == "stereo":
            assert_stereo(next_sound(listener))


@RED
@pytest.mark.parametrize("flag_changes", [True, False])
def test_8_3_api_002_a_new_text_replaces_the_whole_former_one(flag_changes: bool) -> None:
    """[P1] E08-REQ-30"""
    with SdrLab(test_station=True) as app, Display(app) as display:
        app.broadcast_rds(name=NAME, text=TEXT)
        open_radio(app, display)
        first = len(display.states)
        wait_rds(display, NAME, TEXT, seconds=TEXT_LIMIT_S)
        display.read(seconds=1)  # the change comes in the middle of the text
        # Some stations forget to announce the new text.
        app.broadcast_rds(name=NAME, text=OTHER_TEXT, text_flag=flag_changes)
        wait_rds(display, NAME, OTHER_TEXT, seconds=TEXT_LIMIT_S)
        display.read(seconds=5)
        texts = successive([rds_of(state)[1] for state in display.states[first:]])
        assert texts == [None, TEXT, OTHER_TEXT]


@RED
@pytest.mark.parametrize(
    ("sent", "shown"),
    [
        ("  Café crème, ça va être prêt à midi\rxyz", "Café crème, ça va être prêt à midi"),
        ("Midi pile\r", "Midi pile"),
        ("A\x01B", "A B"),  # no such character; spaces follow up to 64, without any end mark
        ("Bonjour\r", "Bonjour"),  # the end mark is the last of its group
    ],
)
def test_8_3_api_003_the_text_stops_at_its_end(sent: str, shown: str) -> None:
    """[P1] E08-REQ-30"""
    with SdrLab(test_station=True) as app, Display(app) as display:
        app.broadcast_rds(name=" NRJ", text=sent)
        open_radio(app, display)
        wait_rds(display, "NRJ", shown, seconds=TEXT_LIMIT_S)
        seen = [rds_of(state) for state in display.states if state["radio"]]
        assert {name for name, _ in seen} <= {None, "NRJ"}
        assert {text for _, text in seen} <= {None, shown}


@RED
def test_8_3_api_004_an_empty_name_and_an_empty_text_show_nothing() -> None:
    """[P2] E08-REQ-29, E08-REQ-30"""
    with SdrLab(test_station=True) as app, Display(app) as display:
        app.broadcast_rds(name=NAME, text=SHORT_TEXT)
        open_radio(app, display)
        wait_rds(display, NAME, SHORT_TEXT.strip(), seconds=TEXT_LIMIT_S)
        app.broadcast_rds(name=" " * 8, text="\r", text_flag=True)
        wait_rds(display, None, None, seconds=TEXT_LIMIT_S)


@RED
def test_8_3_api_005_the_other_version_of_the_groups() -> None:
    """[P1] E08-REQ-29, E08-REQ-30"""
    text = "Ce texte tient en 32 caracteres."
    with SdrLab(test_station=True) as app, Display(app) as display:
        app.broadcast_rds(name=NAME, text=text, version_b=True)
        open_radio(app, display)
        wait_rds(display, NAME, text, seconds=TEXT_LIMIT_S)


@RED
def test_8_3_api_006_a_moving_name_is_never_cut() -> None:
    """[P1] E08-REQ-29"""
    # At each place, no two of them share the same two letters.
    passing = ["LE MATIN", "INFOS 9H", "MUSIQUES", "JAZZCLUB", "ROCK FM!", "POP 1980", "BONJOUR."]
    with SdrLab(test_station=True) as app, Display(app) as display:
        app.broadcast_rds(name=NAME, text=SHORT_TEXT)
        open_radio(app, display)
        first = len(display.states)
        wait_rds(display, NAME, SHORT_TEXT.strip(), seconds=TEXT_LIMIT_S)
        for name in passing:  # none of them comes whole
            app.broadcast_rds(name=name, text=SHORT_TEXT)
            display.read(seconds=0.5)
        app.broadcast_rds(name=OTHER_NAME, text=SHORT_TEXT)
        wait_rds(display, OTHER_NAME, SHORT_TEXT.strip(), seconds=NAME_LIMIT_S)
        names = successive([rds_of(state)[0] for state in display.states[first:]])
        assert names == [None, NAME, OTHER_NAME]


@RED
def test_8_3_api_007_blocks_with_errors_give_no_wrong_character() -> None:
    """[P1] E08-REQ-29, E08-REQ-30"""
    with SdrLab(test_station=True) as app, Display(app) as display:
        app.broadcast_rds(name=NAME, text=TEXT, errors=0.1)
        open_radio(app, display)
        wait_rds(display, NAME, TEXT, seconds=60)
        display.read(seconds=5)
        seen = [rds_of(state) for state in display.states if state["radio"]]
        assert {name for name, _ in seen} == {None, NAME}
        assert {text for _, text in seen} == {None, TEXT}


@RED
def test_8_3_api_008_wrong_characters_with_a_right_check_are_not_shown() -> None:
    """[P1] E08-REQ-29, E08-REQ-30"""
    # Now and then, a check misses an error: the characters are wrong, but never twice the same.
    with SdrLab(test_station=True) as app, Display(app) as display:
        app.broadcast_rds(name=NAME, text=TEXT, forged=True)
        open_radio(app, display)
        display.read(seconds=10)
        app.broadcast_rds(name=NAME, text=TEXT)
        wait_rds(display, NAME, TEXT, seconds=TEXT_LIMIT_S)
        seen = [rds_of(state) for state in display.states if state["radio"]]
        assert {name for name, _ in seen} <= {None, NAME}
        assert {text for _, text in seen} <= {None, TEXT}
        app.broadcast_rds(name=NAME, text=TEXT, forged=True)
        assert set(watch(display, 5)) == {(NAME, TEXT)}


@RED
def test_8_3_api_009_a_bad_reception_never_clears_the_name_and_the_text() -> None:
    """[P1] E08-REQ-29, E08-REQ-30"""
    with SdrLab(test_station=True) as app, Display(app) as display:
        app.broadcast_rds(name=NAME, text=TEXT)
        open_radio(app, display)
        wait_rds(display, NAME, TEXT, seconds=TEXT_LIMIT_S)
        for errors in (0.02, 0.5, 1.0):
            app.broadcast_rds(name=NAME, text=TEXT, errors=errors)
            assert set(watch(display, 5)) == {(NAME, TEXT)}, f"{errors:.0%} of errors"
        app.broadcast_rds(name=NAME, text=TEXT)
        for _ in range(3):
            app.command("skip 240777")
            assert set(watch(display, 1)) == {(NAME, TEXT)}, "samples lost"
        app.broadcast_rds()
        assert set(watch(display, 5)) == {(NAME, TEXT)}, "no RDS any more"
        # The decoder still works.
        app.broadcast_rds(name=OTHER_NAME, text=OTHER_TEXT, text_flag=True)
        wait_rds(display, OTHER_NAME, OTHER_TEXT, seconds=TEXT_LIMIT_S)


@RED
@pytest.mark.parametrize("plain_hz", [99_000_000, 105_500_000])  # in the same band, in another
def test_8_3_api_010_a_new_station_clears_the_name_and_the_text(plain_hz: int) -> None:
    """[P1] E08-REQ-31, E08-REQ-32"""
    with SdrLab(test_station=True) as app, Display(app) as display, Listener(app) as listener:
        app.command(f"plain {plain_hz}")
        app.broadcast_rds(name=NAME, text=SHORT_TEXT)
        open_radio(app, display)
        wait_rds(display, NAME, SHORT_TEXT.strip(), seconds=TEXT_LIMIT_S)
        for watched_s in (1, 1, 10):
            first = len(display.states)
            choose(app, display, plain_hz)
            display.read(seconds=watched_s)
            seen = [rds_of(s) for s in display.states[first:] if station_of(s) == plain_hz]
            assert set(seen) == {(None, None)}

            first = len(display.states)
            choose(app, display, START_STATION_HZ)
            back = [s for s in display.states[first:] if station_of(s) == START_STATION_HZ]
            assert rds_of(back[0]) == (None, None), "the name must be received again"
            wait_rds(display, NAME, SHORT_TEXT.strip(), seconds=TEXT_LIMIT_S)
        choose(app, display, plain_hz)
        assert_stereo(next_sound(listener))


@RED
def test_8_3_api_011_noise_is_not_a_name() -> None:
    """[P1] E08-REQ-29, E08-REQ-30, E08-REQ-32"""
    with SdrLab(test_station=True) as app, Display(app) as display:
        app.broadcast_rds(name=NAME, text=SHORT_TEXT)
        open_radio(app, display)
        wait_rds(display, NAME, SHORT_TEXT.strip(), seconds=TEXT_LIMIT_S)
        choose(app, display, 100_500_000)
        assert set(watch(display, 10)) == {(None, None)}


@RED
def test_8_3_api_012_the_same_station_and_another_gain_keep_the_name() -> None:
    """[P2] E08-REQ-31"""
    with SdrLab(test_station=True) as app, Display(app) as display:
        app.broadcast_rds(name=NAME, text=SHORT_TEXT)
        open_radio(app, display)
        both = (NAME, SHORT_TEXT.strip())
        wait_rds(display, *both, seconds=TEXT_LIMIT_S)
        first = len(display.states)
        assert app.set_station(START_STATION_HZ)[0] == 200
        display.read(seconds=2)
        assert app.tune({"gain_db": 19.7})[0] == 200
        display.wait_state(lambda state: state["gain_db"] == 19.7, seconds=2)
        display.read(seconds=2)
        assert {rds_of(state) for state in display.states[first:]} == {both}


@RED
def test_8_3_api_013_the_name_is_received_again_after_the_spectrum() -> None:
    """[P1] E08-REQ-31"""
    with SdrLab(test_station=True) as app, Display(app) as display:
        app.broadcast_rds(name=NAME, text=SHORT_TEXT)
        open_radio(app, display)
        wait_rds(display, NAME, SHORT_TEXT.strip(), seconds=TEXT_LIMIT_S)
        assert app.set_mode("spectrum")[0] == 200
        wait_mode(display, "spectrum")
        assert display.state["radio"] is None
        app.broadcast_rds(name=OTHER_NAME)
        display.read(seconds=1)
        first = len(display.states)
        assert app.set_mode("fm_radio")[0] == 200
        wait_mode(display, "fm_radio")
        wait_rds(display, OTHER_NAME, None, seconds=NAME_LIMIT_S)
        seen = [rds_of(state) for state in display.states[first:] if state["radio"]]
        assert successive(seen) == [(None, None), (OTHER_NAME, None)]


@RED
@pytest.mark.parametrize("command", ["unplug", f"fail {DRIVER_MESSAGE}"])
def test_8_3_api_014_a_failure_clears_the_name_until_it_is_received_again(command: str) -> None:
    """[P1] E08-REQ-29, decision of the sponsor of 2026-12-31"""
    with SdrLab(test_station=True) as app, Display(app) as display:
        app.broadcast_rds(name=NAME, text=SHORT_TEXT)
        open_radio(app, display)
        wait_rds(display, NAME, SHORT_TEXT.strip(), seconds=TEXT_LIMIT_S)
        first = len(display.states)
        app.command(command)
        display.wait_state(lambda s: s["source"]["error"] is not None, seconds=FAILURE_LIMIT_S)
        assert rds_of(settled(display)) == (None, None)
        app.broadcast_rds(name=OTHER_NAME)  # what is shown next cannot be a memory
        app.command("plug")
        wait_rds(display, OTHER_NAME, None, seconds=RETURN_LIMIT_S + NAME_LIMIT_S)
        failed = [i for i, s in enumerate(display.states) if i >= first and s["source"]["error"]]
        after = [rds_of(state) for state in display.states[failed[0] :]]
        assert successive(after) == [(None, None), (OTHER_NAME, None)]


@RED
def test_8_3_api_015_errors_during_a_change_never_mix_the_old_and_the_new() -> None:
    """[P1] E08-REQ-29, E08-REQ-30"""
    # A part of the new name can come twice before another one comes once.
    broadcasts = [(NAME, "Bonjour a tous\r"), (OTHER_NAME, "Voici la meteo\r")]
    shown = [(name, text.strip()) for name, text in broadcasts]
    with SdrLab(test_station=True) as app, Display(app) as display:
        open_radio(app, display)
        first = len(display.states)
        for i in range(6):
            name, text = broadcasts[i % 2]
            app.broadcast_rds(name=name, text=text, errors=0.2)
            wait_rds(display, *shown[i % 2], seconds=30)
        names, texts = zip(*[rds_of(state) for state in display.states[first:]], strict=True)
        assert successive(names) == [None] + 3 * [NAME, OTHER_NAME]
        assert successive(texts) == [None] + 3 * [text for _, text in shown]

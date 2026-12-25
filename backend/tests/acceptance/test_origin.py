"""Story 1: only the configured hosts and origins reach SDR Lab (E01-REQ-08, AD-8).

Each refused request has exactly one wrong header, so the refusal can only come from it.
"""

import json

import pytest

from harness import LINE_BYTES, Display, SdrLab

WS_PATH = "/ws?page=intruder&attempt=0"
STRANGER = "evil.example:8000"


# Red scaffold: awaiting the implementation of story 1.
@pytest.mark.skip(reason="red: story 1 is not implemented yet")
def test_1_1_api_004_http_with_unknown_host_is_refused() -> None:
    """[P1] E01-REQ-08"""
    with SdrLab() as app:
        status, body = app.request(host=STRANGER)
    assert status == 403
    assert json.loads(body)["code"] == "host_not_allowed"


# Red scaffold: awaiting the implementation of story 1.
@pytest.mark.skip(reason="red: story 1 is not implemented yet")
def test_1_1_api_005_http_with_unknown_origin_is_refused() -> None:
    """[P1] E01-REQ-08"""
    with SdrLab() as app:
        status, body = app.request(origin=f"http://{STRANGER}")
    assert status == 403
    assert json.loads(body)["code"] == "origin_not_allowed"


# Red scaffold: awaiting the implementation of story 1.
@pytest.mark.skip(reason="red: story 1 is not implemented yet")
def test_1_1_api_006_websocket_with_unknown_host_is_refused() -> None:
    """[P1] E01-REQ-08"""
    with SdrLab() as app:
        status, body = app.request(
            WS_PATH, host=STRANGER, origin=f"http://{app.host}", websocket=True
        )
    assert status == 403
    assert len(body) < LINE_BYTES


# Red scaffold: awaiting the implementation of story 1.
@pytest.mark.skip(reason="red: story 1 is not implemented yet")
def test_1_1_api_007_websocket_with_unknown_origin_is_refused() -> None:
    """[P1] E01-REQ-08"""
    with SdrLab() as app:
        status, body = app.request(WS_PATH, origin=f"http://{STRANGER}", websocket=True)
    assert status == 403
    assert len(body) < LINE_BYTES


# Red scaffold: awaiting the implementation of story 1.
@pytest.mark.skip(reason="red: story 1 is not implemented yet")
def test_1_1_api_008_configured_host_and_origin_are_accepted() -> None:
    """[P1] E01-REQ-08"""
    with SdrLab(extra_host="sdrlab.test") as app:
        status, _ = app.request(host=app.extra_host, origin=f"http://{app.extra_host}")
        assert status == 200
        with Display(app, host=app.extra_host) as display:
            assert len(display.read(seconds=5, count=1)) == 1


# Red scaffold: awaiting the implementation of story 1.
@pytest.mark.skip(reason="red: story 1 is not implemented yet")
def test_1_1_api_009_http_without_origin_is_accepted() -> None:
    """[P1] E01-REQ-08"""
    with SdrLab() as app:
        status, _ = app.request()
    assert status == 200


# Red scaffold: awaiting the implementation of story 1.
@pytest.mark.skip(reason="red: story 1 is not implemented yet")
def test_1_1_api_010_websocket_without_origin_is_refused() -> None:
    """[P1] E01-REQ-08"""
    with SdrLab() as app:
        status, body = app.request(WS_PATH, websocket=True)
    assert status == 403
    assert len(body) < LINE_BYTES

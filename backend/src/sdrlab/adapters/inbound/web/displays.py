"""Send the live spectrum to every connected browser page."""

import asyncio
from collections import deque
from contextlib import suppress

from starlette.websockets import WebSocket, WebSocketDisconnect

from ....core.domain import RadioState, SourceFailure, SpectrumLine
from ....core.ports import IqSource
from ....core.usecases.follow_displays import DisplayFollower
from .messages import decode_ack, encode_line, encode_state

MAX_UNCONFIRMED_LINES = 10
STATE_INTERVAL_S = 0.5
_PAGE_CLOSED_CODES = (1000, 1001)


class _Display:
    """One connection. Its backlog is bounded, however slow the browser is."""

    def __init__(self) -> None:
        self.lines: deque[bytes] = deque()
        self.unconfirmed: deque[int] = deque()
        self.state_due = False
        self.wake = asyncio.Event()

    def offer(self, number: int, message: bytes) -> None:
        if len(self.unconfirmed) >= MAX_UNCONFIRMED_LINES:
            return
        self.unconfirmed.append(number)
        self.lines.append(message)
        self.wake.set()

    def forget_waiting(self) -> None:
        """Drop the lines that have not left yet: the browser will never confirm them."""
        for _ in range(len(self.lines)):
            self.lines.pop()
            self.unconfirmed.pop()

    def confirm(self, number: int) -> bool:
        """Return whether `number` confirms at least one new line."""
        confirmed = False
        while self.unconfirmed and self.unconfirmed[0] <= number:
            self.unconfirmed.popleft()
            confirmed = True
        return confirmed

    def request_state(self) -> None:
        self.state_due = True
        self.wake.set()


class Displays:
    """All methods run in the event loop."""

    def __init__(self, source: IqSource, follower: DisplayFollower) -> None:
        self._source = source
        self._follower = follower
        self._connected: set[_Display] = set()
        self._state: str | None = None
        self._last_line: SpectrumLine | None = None
        self._signal: tuple[SourceFailure | None, bool, int] = (None, False, 0)
        self._radio: RadioState | None = None
        self._reception = 0  # goes up at each failure: the signal shown so far is over

    def publish(self, line: SpectrumLine, saturated: bool, lost_samples: int) -> None:
        self._last_line = line
        self._set_state(None, saturated, lost_samples)
        message = encode_line(line)
        for display in self._connected:
            display.offer(line.number, message)

    def publish_failure(self, failure: SourceFailure, lost_samples: int) -> None:
        self._reception += 1
        for display in self._connected:
            display.forget_waiting()  # they would come after the state that ends their signal
        self._set_state(failure, False, lost_samples)

    def publish_radio(self, radio: RadioState | None) -> None:
        self._radio = radio
        if self._state is not None:  # nothing is known of the source before the first state
            self._set_state(*self._signal)

    def _set_state(self, failure: SourceFailure | None, saturated: bool, lost: int) -> None:
        self._signal = (failure, saturated, lost)
        line = self._last_line
        limits = self._source.limits if line else None
        state = encode_state(
            self._source.kind,
            failure,
            self._reception,
            limits,
            line,
            saturated,
            lost,
            self._radio,
        )
        if state != self._state:
            self._state = state
            self._request_states()

    async def watch(self) -> None:
        """Repeat the state and look for interruptions, until cancelled."""
        while True:
            self._follower.check()
            self._request_states()
            await asyncio.sleep(STATE_INTERVAL_S)

    async def serve(self, socket: WebSocket, page: str, attempt: int) -> None:
        """Serve one browser page until it disconnects."""
        await socket.accept()
        display = _Display()
        display.request_state()
        self._connected.add(display)
        sending = asyncio.create_task(self._send(socket, display))
        code = None
        try:
            while True:
                number = decode_ack(await socket.receive_text())
                if number is not None and display.confirm(number):
                    self._follower.confirmed(page, display, attempt)
        except WebSocketDisconnect as disconnection:
            code = disconnection.code
        finally:
            self._connected.discard(display)
            sending.cancel()
            self._follower.disconnected(page, display, page_closed=code in _PAGE_CLOSED_CODES)

    def _request_states(self) -> None:
        for display in self._connected:
            display.request_state()

    async def _send(self, socket: WebSocket, display: _Display) -> None:
        # A failed send means that the page has left: `serve` learns it from its own side.
        with suppress(WebSocketDisconnect, RuntimeError):
            while True:
                await display.wake.wait()
                display.wake.clear()
                if display.state_due and self._state is not None:
                    display.state_due = False
                    await socket.send_text(self._state)
                while display.lines:
                    await socket.send_bytes(display.lines.popleft())

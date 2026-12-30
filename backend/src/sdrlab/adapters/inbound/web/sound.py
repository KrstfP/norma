"""Send the sound of the radio to the browser pages that ask for it (AD-18)."""

import asyncio
from collections import deque
from contextlib import suppress

import numpy as np
from starlette.websockets import WebSocket, WebSocketDisconnect

from .messages import decode_ack, encode_sound

MAX_UNCONFIRMED_PACKETS = 10  # 0.5 s
MAX_WAITING_PACKETS = 10


class _Listener:
    """One connection. A late browser loses its oldest waiting packets."""

    def __init__(self) -> None:
        self.waiting: deque[tuple[int, bytes]] = deque(maxlen=MAX_WAITING_PACKETS)
        self.unconfirmed: deque[int] = deque()
        self.wake = asyncio.Event()

    def confirm(self, number: int) -> None:
        while self.unconfirmed and self.unconfirmed[0] <= number:
            self.unconfirmed.popleft()
        self.wake.set()

    def next_packet(self) -> bytes | None:
        if not self.waiting or len(self.unconfirmed) >= MAX_UNCONFIRMED_PACKETS:
            return None
        number, message = self.waiting.popleft()
        self.unconfirmed.append(number)
        return message


class SoundSender:
    """All methods run in the event loop."""

    def __init__(self) -> None:
        self._connected: set[_Listener] = set()

    def publish(self, number: int, samples: np.ndarray) -> None:
        if not self._connected:
            return
        message = encode_sound(number, samples)
        for listener in self._connected:
            listener.waiting.append((number, message))
            listener.wake.set()

    def forget_waiting(self) -> None:
        """The sound published so far is over."""
        for listener in self._connected:
            listener.waiting.clear()

    async def serve(self, socket: WebSocket) -> None:
        """Serve one browser page until it disconnects."""
        await socket.accept()
        listener = _Listener()
        self._connected.add(listener)
        sending = asyncio.create_task(self._send(socket, listener))
        try:
            while True:
                number = decode_ack(await socket.receive_text(), "packet_number")
                if number is not None:
                    listener.confirm(number)
        except WebSocketDisconnect:
            pass
        finally:
            self._connected.discard(listener)
            sending.cancel()

    async def _send(self, socket: WebSocket, listener: _Listener) -> None:
        # A failed send means that the page has left: `serve` learns it from its own side.
        with suppress(WebSocketDisconnect, RuntimeError):
            while True:
                await listener.wake.wait()
                listener.wake.clear()
                while message := listener.next_packet():
                    await socket.send_bytes(message)

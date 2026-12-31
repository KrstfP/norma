"""HTTP and WebSocket interface."""

from collections.abc import Callable
from contextlib import AbstractAsyncContextManager
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, Query, WebSocket
from fastapi.staticfiles import StaticFiles

from ....core.ports import IqSource
from ....core.usecases.tune_receiver import ReceiverTuner
from .displays import Displays
from .origin import OriginGuard
from .receiver import add_receiver_commands
from .sound import SoundSender


def create_web_app(
    displays: Displays,
    sound: SoundSender,
    tuner: ReceiverTuner,
    source: IqSource,
    allowed_hosts: frozenset[str],
    static_dir: Path,
    lifespan: Callable[[FastAPI], AbstractAsyncContextManager[None]],
) -> FastAPI:
    app = FastAPI(title="SDR Lab", lifespan=lifespan, docs_url=None, redoc_url=None)
    app.add_middleware(OriginGuard, allowed_hosts=allowed_hosts)

    @app.websocket("/ws")
    async def spectrum(
        socket: WebSocket,
        page: Annotated[str, Query(min_length=1, max_length=64)],
        attempt: Annotated[int, Query(ge=0)],
    ) -> None:
        await displays.serve(socket, page, attempt)

    @app.websocket("/ws/audio")
    async def audio(socket: WebSocket) -> None:
        await sound.serve(socket)

    add_receiver_commands(app, tuner, source)
    app.mount("/", StaticFiles(directory=static_dir, html=True))
    return app


__all__ = ["Displays", "SoundSender", "create_web_app"]

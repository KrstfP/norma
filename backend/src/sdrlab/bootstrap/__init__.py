"""Read the configuration, choose the source and assemble the application."""

import asyncio
import os
import signal
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager, suppress
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from fastapi import FastAPI

from ..adapters.inbound.web import Displays, SoundSender, create_web_app
from ..adapters.outbound.journal import JsonJournal
from ..adapters.outbound.rtlsdr import RtlSdrSource
from ..adapters.outbound.simulated import SimulatedSource
from ..core.domain import RadioState, SourceFailure, SpectrumLine
from ..core.ports import IqSource
from ..core.usecases.follow_displays import DisplayFollower
from ..core.usecases.observe_spectrum import SpectrumObserver
from ..core.usecases.play_radio import RadioPlayer
from ..core.usecases.tune_receiver import ReceiverTuner


@dataclass(frozen=True)
class Settings:
    source: str = "simulated"
    sample_rate_hz: int = 2_400_000  # for a real receiver
    bind_address: str = "0.0.0.0"
    port: int = 8000
    allowed_hosts: frozenset[str] = frozenset({"localhost:8000", "127.0.0.1:8000"})
    ffts_per_line: int = 59  # the whole signal at 2.4 MS/s (AD-11)
    static_dir: Path = Path("frontend/dist")

    @classmethod
    def from_env(cls) -> Settings:
        def read(name: str, default: object) -> str:
            return os.environ.get(f"SDRLAB_{name}", str(default))

        hosts = read("ALLOWED_HOSTS", ",".join(sorted(cls.allowed_hosts))).split(",")
        return cls(
            source=read("SOURCE", cls.source),
            sample_rate_hz=int(read("SAMPLE_RATE_HZ", cls.sample_rate_hz)),
            bind_address=read("BIND_ADDRESS", cls.bind_address),
            port=int(read("PORT", cls.port)),
            allowed_hosts=frozenset(host.strip().lower() for host in hosts if host.strip()),
            ffts_per_line=int(read("FFTS_PER_LINE", cls.ffts_per_line)),
            static_dir=Path(read("STATIC_DIR", cls.static_dir)),
        )


def _create_source(settings: Settings) -> IqSource:
    match settings.source:
        case "simulated":
            return SimulatedSource()
        case "rtlsdr":
            return RtlSdrSource(settings.sample_rate_hz)
        case _:
            raise ValueError(f"unknown SDRLAB_SOURCE: {settings.source}")


def create_app(settings: Settings, source: IqSource | None = None) -> FastAPI:
    """Assemble the application, on `source` when given (AD-14)."""
    source = source or _create_source(settings)
    journal = JsonJournal()
    displays = Displays(source, DisplayFollower(journal))
    sound = SoundSender()

    def in_loop(work: Callable[..., None], *args: object) -> None:
        with suppress(RuntimeError):  # the loop closes before the last line at shutdown
            app.state.loop.call_soon_threadsafe(work, *args)

    def publish_radio(state: RadioState | None) -> None:
        in_loop(displays.publish_radio, state)

    def publish_sound(number: int, samples: np.ndarray) -> None:
        in_loop(sound.publish, number, samples)

    radio = RadioPlayer(publish_radio, publish_sound, lambda: in_loop(sound.forget_waiting))

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        app.state.loop = asyncio.get_running_loop()

        def publish(line: SpectrumLine, saturated: bool, lost_samples: int) -> None:
            in_loop(displays.publish, line, saturated, lost_samples)

        def publish_failure(failure: SourceFailure, lost_samples: int) -> None:
            in_loop(displays.publish_failure, failure, lost_samples)

        def stop_process() -> None:
            # A bug, not a failure of the receiver: let the container restart (AD-1).
            app.state.failed = True
            os.kill(os.getpid(), signal.SIGTERM)

        observer = app.state.observer = SpectrumObserver(
            source,
            journal,
            settings.ffts_per_line,
            publish,
            publish_failure,
            stop_process,
            radio,
        )
        journal.write("app_started", source=source.kind)
        observer.start()
        watching = asyncio.create_task(displays.watch())
        try:
            yield
        finally:
            watching.cancel()
            await asyncio.to_thread(observer.stop)

    app = create_web_app(
        displays,
        sound,
        ReceiverTuner(source, lambda: app.state.observer.failure is None, radio),
        source,
        settings.allowed_hosts,
        settings.static_dir,
        lifespan,
    )
    app.state.failed = False
    return app

"""Run SDR Lab: python -m sdrlab."""

import signal
import sys

import uvicorn

from .bootstrap import Settings, create_app


def main() -> None:
    settings = Settings.from_env()
    app = create_app(settings)
    # Uvicorn stops cleanly on SIGTERM, then raises it again: this chooses the exit code.
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(1 if app.state.failed else 0))
    uvicorn.run(
        app,
        host=settings.bind_address,
        port=settings.port,
        ws_ping_timeout=60,  # keeps a browser that is blocked for 30 s
        timeout_graceful_shutdown=3,
        access_log=False,  # the standard output belongs to the journal
        log_level="warning",
    )


if __name__ == "__main__":
    main()

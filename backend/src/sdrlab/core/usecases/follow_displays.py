"""Follow what each browser page receives, and record its interruptions (AD-12)."""

import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime

from ..ports import Journal

INTERRUPTION_AFTER_S = 1.0


@dataclass
class _Page:
    connection: object
    confirmed_s: float  # monotonic
    confirmed_at: datetime
    interrupted: bool = False


class DisplayFollower:
    """A page counts from its first confirmed line.

    Durations use the monotonic clock: a correction of the UTC time is not an interruption.

    A page may reconnect before the backend notices that its former connection is dead: only its
    latest connection speaks for it.
    """

    def __init__(
        self,
        journal: Journal,
        monotonic: Callable[[], float] = time.monotonic,
        utc_now: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._journal = journal
        self._monotonic = monotonic
        self._utc_now = utc_now
        self._pages: dict[str, _Page] = {}

    def confirmed(self, page: str, connection: object, attempt: int) -> None:
        """The browser confirmed a new line."""
        known = self._pages.get(page)
        if known is None:
            self._journal.write("display_resumed" if attempt else "display_opened", page=page)
        else:
            if known.connection is not connection:
                self._interrupt(page, known)
            if known.interrupted:
                self._journal.write("display_resumed", page=page)
        self._pages[page] = _Page(connection, self._monotonic(), self._utc_now())

    def disconnected(self, page: str, connection: object, *, page_closed: bool) -> None:
        known = self._pages.get(page)
        if known is None or known.connection is not connection:
            return
        if page_closed:
            self._journal.write("display_closed", page=page)
        else:
            self._interrupt(page, known)
        # A later connection tells by its attempt number that it is a resumption.
        del self._pages[page]

    def check(self) -> None:
        """Record the pages that stopped confirming. To be called several times per second."""
        now_s = self._monotonic()
        for page, known in self._pages.items():
            if now_s - known.confirmed_s > INTERRUPTION_AFTER_S:
                self._interrupt(page, known)

    def _interrupt(self, page: str, known: _Page) -> None:
        if not known.interrupted:
            known.interrupted = True
            self._journal.write("display_interrupted", page=page, since=known.confirmed_at)

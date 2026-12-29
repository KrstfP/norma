"""What the core needs from the outside."""

from typing import Protocol

from ..domain import IqBlock, ReceiverLimits, ReceiverSettings


class SettingRefused(Exception):
    """The receiver refused a setting and kept the former ones. Carries its own message."""


class SourceAbsent(OSError):
    """There is no receiver."""


class SourceUnavailable(Exception):
    """The receiver takes no command, because it is absent or does not work."""


class IqSource(Protocol):
    """A stream of IQ samples, delivered in real time.

    `limits` and `settings` may be missing until `open` returns.

    `open` and `read_block` raise SourceAbsent when there is no receiver, or another OSError with
    the message of a receiver that does not work. The source is then closed, and opened again
    later: it takes back its last settings.
    """

    kind: str
    limits: ReceiverLimits
    settings: ReceiverSettings  # last settings applied

    def open(self) -> None: ...

    def apply(self, settings: ReceiverSettings) -> None:
        """Use these settings, within the limits, for the next blocks. Called from any thread.

        Raise SettingRefused when the receiver does not take them, SourceUnavailable when closed.
        """
        ...

    def read_block(self) -> IqBlock:
        """Block until the next samples are ready. Called from the acquisition thread."""
        ...

    def close(self) -> None:
        """End `read_block`. Called from any thread, and without effect on a closed source."""
        ...


class Journal(Protocol):
    """Record of the events that matter to the operator. Can be called from any thread."""

    def write(self, event: str, **fields: object) -> None:
        """Record an event at the current time. Datetime fields must carry a time zone."""
        ...


__all__ = ["IqSource", "Journal", "SettingRefused", "SourceAbsent", "SourceUnavailable"]

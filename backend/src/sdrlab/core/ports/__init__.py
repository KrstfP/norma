"""What the core needs from the outside."""

from typing import Protocol

from ..domain import IqBlock


class IqSource(Protocol):
    """A stream of IQ samples, delivered in real time."""

    kind: str

    def open(self) -> None: ...

    def read_block(self) -> IqBlock:
        """Block until the next samples are ready. Called from the acquisition thread."""
        ...

    def close(self) -> None: ...


class Journal(Protocol):
    """Record of the events that matter to the operator. Can be called from any thread."""

    def write(self, event: str, **fields: object) -> None:
        """Record an event at the current time. Datetime fields must carry a time zone."""
        ...


__all__ = ["IqSource", "Journal"]

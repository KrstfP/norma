"""Journal written as one JSON object per line."""

import json
import sys
from datetime import UTC, datetime


def _utc_text(moment: object) -> str:
    if not isinstance(moment, datetime):
        raise TypeError(f"cannot write {type(moment).__name__} in the journal")
    return moment.astimezone(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")


class JsonJournal:
    """Write to the standard output, which nothing else may use."""

    def write(self, event: str, **fields: object) -> None:
        entry = {"time": datetime.now(UTC), "event": event, **fields}
        # A single write keeps the lines of concurrent threads whole.
        sys.stdout.write(json.dumps(entry, default=_utc_text) + "\n")
        sys.stdout.flush()

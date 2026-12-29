"""Messages exchanged with the browser. Format: _bmad-output/arch-sdr-lab/contrat-interface.md."""

import json
import struct
from dataclasses import asdict

import numpy as np

from ....core.domain import ReceiverLimits, SourceFailure, SpectrumLine

_HEADER = struct.Struct("<BBHIddIf")
_FORMAT_VERSION = 1
_SPECTRUM_LINE = 1


def encode_line(line: SpectrumLine) -> bytes:
    levels = np.clip(np.round(-2 * line.levels_dbfs), 0, 255).astype(np.uint8)
    header = _HEADER.pack(
        _FORMAT_VERSION,
        _SPECTRUM_LINE,
        len(levels),
        line.number,
        line.time_s * 1000,
        line.center_frequency_hz,
        line.sample_rate_hz,
        line.gain_db,
    )
    return header + levels.tobytes()


def encode_state(
    source_kind: str,
    failure: SourceFailure | None,
    reception: int,
    limits: ReceiverLimits | None,
    line: SpectrumLine | None,
    saturated: bool,
    lost_samples: int,
) -> str:
    """`line` is the last one, and `limits` come with it: both are None before the first line."""
    error = failure and {
        "code": "absent" if failure.absent else "failed",
        "message": failure.message,
    }
    return json.dumps(
        {
            "type": "state",
            "source": {"kind": source_kind, "error": error},
            "reception": reception,
            "center_frequency_hz": line and line.center_frequency_hz,
            "sample_rate_hz": line and line.sample_rate_hz,
            "gain_db": line and line.gain_db,
            "limits": limits and asdict(limits),
            "saturated": saturated,
            "lost_samples": lost_samples,
        }
    )


def decode_ack(text: str) -> int | None:
    """Return the confirmed line number, or None for any other message."""
    try:
        message = json.loads(text)
    except ValueError:
        return None
    if not isinstance(message, dict) or message.get("type") != "ack":
        return None
    number = message.get("line_number")
    return number if type(number) is int else None

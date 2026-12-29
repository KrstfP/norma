"""Run SDR Lab on a simulated RTL-SDR driver, driven by commands on stdin (AD-14).

The driver takes cu8 samples in real time, like the dongle: a setting changes the samples taken
from then on, never those that already wait for their delivery. While a setting is on its way and
for 10 ms after it, the samples hold a loud marker 900 kHz below the centre, and no carrier.

Commands:
  carrier HZ       move the only carrier, at -50 dBFS with a gain of 0 dB
  hold SECONDS     deliver nothing for a while, then everything that waits, in one go
  lag SECONDS      deliver each buffer this late, until another lag
  drop SHARE       lose a share of the samples (0 to 1), by pieces of 8 192
  clip SHARE       put a share of the samples (0 to 1) at a stop, on I and on Q
  step HZ          tune only to the multiples of a step, like a coarse synthesiser
  refuse MESSAGE   fail once, on the next setting: the tuner is lost until a setting succeeds

It reports on stderr, one line each: `dongle {"set": NAME, "value": VALUE}` once a setting is
active, and `dongle {"lost": TOTAL}` after each loss.
"""

import json
import os
import sys
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
import uvicorn
from sdrlab.adapters.outbound.rtlsdr import RtlSdrSource
from sdrlab.bootstrap import Settings, create_app
from sdrlab.core.domain import ReceiverLimits

# Uneven steps, from 0 to 49.6 dB, and limits that differ from those of the simulated source.
# fmt: off
GAINS_DB = (0.0, 0.9, 1.4, 2.7, 3.7, 7.7, 8.7, 12.5, 14.4, 15.7, 16.6, 19.7, 20.7, 22.9, 25.4,
            28.0, 29.7, 32.8, 33.8, 36.4, 37.2, 38.6, 40.2, 42.1, 43.4, 43.9, 44.5, 48.0, 49.6)
# fmt: on
LIMITS = ReceiverLimits(22_000_000, 1_100_000_000, GAINS_DB)
CARRIER_DBFS = -50  # with a gain of 0 dB
MARKER_OFFSET_HZ = -900_000
MARKER_DBFS = -10
TRANSFER_S = 0.005  # time taken by a setting
SETTLING_S = 0.010
LOST_PIECE = 8_192


@dataclass(frozen=True)
class Tuning:
    start: int  # position in the stream of the first sample taken this way
    center_frequency_hz: int
    gain_db: float
    settled: bool


class TestDongle:
    limits = LIMITS

    def __init__(self, sample_rate_hz: int) -> None:
        self.sample_rate_hz = sample_rate_hz
        self.carrier_hz = 100_300_000
        self.held_until = 0.0
        self.lag_s = 0.0
        self.lost_share = 0.0
        self.clipped_share = 0.0
        self.step_hz = 1
        self.refusal: str | None = None
        self._frequency_hz = 0
        self._gain_db = GAINS_DB[-1]  # what an earlier program may have left
        self._started_at = time.monotonic()
        self._tunings = [Tuning(0, 0, self._gain_db, False)]
        self._lock = threading.Lock()
        self._cancelled = threading.Event()
        self._random = np.random.default_rng(1)
        # Noise that also spreads the rounding of the 8-bit samples.
        self._noise = self._random.normal(0, 0.5, 1 << 20).astype(np.float32)

    # ---- Settings, called from the threads of the application ----

    def set_center_frequency(self, frequency_hz: int) -> int:
        active = round(frequency_hz / self.step_hz) * self.step_hz
        return self._set("center_frequency_hz", active)

    def set_gain(self, gain_db: float) -> float:
        assert gain_db in GAINS_DB, f"the tuner has no gain of {gain_db} dB"
        return self._set("gain_db", gain_db)

    def _set(self, name: str, value: float) -> float:
        self._change(settled=False, after_s=0)
        time.sleep(TRANSFER_S)
        refusal, self.refusal = self.refusal, None
        if refusal is None:
            if name == "gain_db":
                self._gain_db = value
            else:
                self._frequency_hz = value
            report(set=name, value=value)
        if refusal is not None:
            raise OSError(refusal)
        self._change(settled=True, after_s=SETTLING_S)
        return value

    def _change(self, *, settled: bool, after_s: float) -> None:
        position = round((time.monotonic() + after_s - self._started_at) * self.sample_rate_hz)
        with self._lock:
            # A new setting may come before the end of the settling of the former one.
            self._tunings = [t for t in self._tunings if t.start < position]
            self._tunings.append(Tuning(position, self._frequency_hz, self._gain_db, settled))

    # ---- Samples ----

    def read(self, on_samples: Callable[[bytes], None], size: int) -> None:
        count = size // 2
        position = round((time.monotonic() - self._started_at) * self.sample_rate_hz)
        lost = 0
        while not self._cancelled.is_set():
            pieces = self._random.binomial(count // LOST_PIECE, self.lost_share)
            if pieces:
                position += pieces * LOST_PIECE
                lost += pieces * LOST_PIECE
                report(lost=lost)
            end = position + count
            taken_at = self._started_at + end / self.sample_rate_hz
            while (wait_s := max(taken_at + self.lag_s, self.held_until) - time.monotonic()) > 0:
                if self._cancelled.wait(wait_s):
                    return
            on_samples(self._samples(position, end))
            position = end

    def _samples(self, start: int, end: int) -> bytes:
        with self._lock:
            # The last tuning that starts before this buffer still applies to its first samples.
            while len(self._tunings) > 1 and self._tunings[1].start <= start:
                self._tunings.pop(0)
            tunings = [t for t in self._tunings if t.start < end]
        signal = np.zeros(end - start, np.complex64)
        for i, tuning in enumerate(tunings):
            first = max(start, tuning.start)
            last = tunings[i + 1].start if i + 1 < len(tunings) else end
            signal[first - start : last - start] = self._tone(tuning, first, last)
        offset = int(self._random.integers(len(self._noise) - 2 * len(signal)))
        raw = 127.5 + 127.5 * signal.view(np.float32)
        raw += self._noise[offset : offset + len(raw)]
        samples = np.clip(np.rint(raw), 1, 254).astype(np.uint8)  # only `clip` reaches a stop
        clipped = round(self.clipped_share * len(signal))
        for sample in np.linspace(0, len(signal), clipped, endpoint=False).astype(int):
            samples[2 * sample : 2 * sample + 2] = 255
        return samples.tobytes()

    def _tone(self, tuning: Tuning, first: int, last: int) -> np.ndarray | float:
        if tuning.settled:
            offset_hz = self.carrier_hz - tuning.center_frequency_hz
            level_dbfs = CARRIER_DBFS + tuning.gain_db
        else:
            offset_hz, level_dbfs = MARKER_OFFSET_HZ, MARKER_DBFS
        if abs(offset_hz) >= self.sample_rate_hz / 2:
            return 0.0
        turns = np.arange(first, last) * offset_hz % self.sample_rate_hz / self.sample_rate_hz
        return 10 ** (level_dbfs / 20) * np.exp(2j * np.pi * turns)

    def cancel(self) -> None:
        self._cancelled.set()

    def close(self) -> None:
        assert self._cancelled.is_set()

    def follow_commands(self) -> None:
        for command in sys.stdin:
            match command.strip().split(maxsplit=1):
                case ["carrier", frequency_hz]:
                    self.carrier_hz = int(frequency_hz)
                case ["hold", seconds]:
                    self.held_until = time.monotonic() + float(seconds)
                case ["lag", seconds]:
                    self.lag_s = float(seconds)
                case ["drop", share]:
                    self.lost_share = float(share)
                case ["clip", share]:
                    self.clipped_share = float(share)
                case ["step", step_hz]:
                    self.step_hz = int(step_hz)
                case ["refuse", message]:
                    self.refusal = message


def report(**fields: object) -> None:
    print(f"dongle {json.dumps(fields)}", file=sys.stderr, flush=True)


def open_dongle(sample_rate_hz: int) -> TestDongle:
    dongle = TestDongle(sample_rate_hz)
    threading.Thread(target=dongle.follow_commands, daemon=True).start()
    return dongle


if __name__ == "__main__":
    settings = Settings.from_env()
    uvicorn.run(
        create_app(settings, RtlSdrSource(settings.sample_rate_hz, open_dongle)),
        host=os.environ["SDRLAB_BIND_ADDRESS"],
        port=int(os.environ["SDRLAB_PORT"]),
        ws_ping_timeout=60,
        access_log=False,  # stdout belongs to the journal
    )

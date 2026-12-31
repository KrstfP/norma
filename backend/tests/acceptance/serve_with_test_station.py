"""Run SDR Lab on an FM broadcast station made for the tests (AD-14, AD-20).

The station plays 1 kHz on the left and 3 kHz on the right, in stereo, with a 19 kHz pilot. Outside
of it, there is only noise. On demand, it sends its name and its text (RDS, see rds_signal.py).

Commands on stdin:
  station HZ     move the station
  mono           broadcast (left + right) / 2 without any pilot
  stereo         broadcast in stereo again
  rds JSON       send these fields of rds_signal.Broadcast; null stops the RDS
  plain HZ       add a second station, the same without RDS
  skip COUNT     lose this many samples before the next block, and declare them
  clip SHARE     put a share of the samples (0 to 1) at full scale, on I and on Q
  unplug         there is no SDR any more
  fail MESSAGE   the SDR is there, but does not work
  plug           the SDR works again

The signal comes from the broadcasting standard (ITU-R BS.450, pilot-tone system), never from the
demodulator of SDR Lab. It has no pre-emphasis: this changes the levels, not the separation.
"""

import functools
import json
import os
import sys
import threading
import time

import numpy as np
import uvicorn
from sdrlab.bootstrap import Settings, create_app
from sdrlab.core.domain import IqBlock, ReceiverLimits, ReceiverSettings
from sdrlab.core.ports import SourceAbsent

import rds_signal

SAMPLE_RATE_HZ = 2_400_000
PERIOD = SAMPLE_RATE_HZ // 1000  # every tone is a multiple of 1 kHz: the signal repeats each 1 ms
PERIODS_PER_BLOCK = 25
SAMPLES_PER_BLOCK = PERIODS_PER_BLOCK * PERIOD
DEVIATION_HZ = 75_000
STATION_LEVEL = 0.3  # of full scale
NOISE_LEVEL = 0.003


@functools.cache
def fm_period(stereo: bool) -> np.ndarray:
    """Return 1 ms of the station, at the centre of the band."""
    t = np.arange(PERIOD) / SAMPLE_RATE_HZ
    left, right = np.sin(2 * np.pi * 1000 * t), np.sin(2 * np.pi * 3000 * t)
    multiplex = 0.9 * (left + right) / 2
    if stereo:
        # The subcarrier crosses zero upwards each time that the pilot crosses zero.
        multiplex += 0.9 * (left - right) / 2 * np.sin(2 * np.pi * 38_000 * t)
        multiplex += 0.1 * np.sin(2 * np.pi * 19_000 * t)
    turns = np.cumsum(DEVIATION_HZ * multiplex) / SAMPLE_RATE_HZ
    return (STATION_LEVEL * np.exp(2j * np.pi * turns)).astype(np.complex64)


@functools.lru_cache(maxsize=8)
def fm_block(offset_hz: int, stereo: bool, position: int) -> np.ndarray:
    """Return one block of the station, `offset_hz` away from the centre."""
    turns = np.arange(SAMPLES_PER_BLOCK) * offset_hz % SAMPLE_RATE_HZ / SAMPLE_RATE_HZ
    period = np.roll(fm_period(stereo), -position)
    carrier = np.exp(2j * np.pi * turns).astype(np.complex64)
    return np.tile(period, PERIODS_PER_BLOCK) * carrier


class StationSource:
    kind = "simulated"
    limits = ReceiverLimits(24_000_000, 1_766_000_000, (0.0, 9.0, 19.7, 28.0, 49.6))
    settings = ReceiverSettings(100_000_000, 28.0)

    def __init__(self) -> None:
        rng = np.random.default_rng(1)
        self._noise = rng.normal(0, NOISE_LEVEL, 2 * SAMPLES_PER_BLOCK).astype(np.float32)
        self._station_hz = 100_000_000
        self._plain_hz: int | None = None
        self._stereo = True
        self._rds = rds_signal.Station()
        self._rds_turns = 0.0  # phase that the RDS has given to the carrier so far
        self._clipped_share = 0.0
        self._skipped = 0
        self._position = 0
        self._failure: OSError | None = None
        self._next_block_at = 0.0

    def open(self) -> None:
        if self._failure:
            raise self._failure
        self._next_block_at = time.monotonic()

    def apply(self, settings: ReceiverSettings) -> None:
        self.settings = settings

    def read_block(self) -> IqBlock:
        self._next_block_at += SAMPLES_PER_BLOCK / SAMPLE_RATE_HZ
        time.sleep(max(0, self._next_block_at - time.monotonic()))
        if self._failure:
            raise self._failure
        settings = self.settings
        lost, self._skipped = self._skipped, 0
        self._position += lost
        signal = self._station(self._station_hz - settings.center_frequency_hz)
        if self._rds.broadcast:
            signal = signal * self._rds_phase()
        if self._plain_hz is not None:
            signal = signal + self._station(self._plain_hz - settings.center_frequency_hz)
        self._position += SAMPLES_PER_BLOCK
        values = signal.view(np.float32) + self._noise
        samples = np.rint(32767 * values).astype("<i2")
        clipped = round(self._clipped_share * SAMPLES_PER_BLOCK)
        for sample in np.linspace(0, SAMPLES_PER_BLOCK, clipped, endpoint=False).astype(int):
            samples[2 * sample : 2 * sample + 2] = 32767
        return IqBlock(
            samples=samples,
            sample_format="ci16_le",
            center_frequency_hz=settings.center_frequency_hz,
            sample_rate_hz=SAMPLE_RATE_HZ,
            gain_db=settings.gain_db,
            lost_samples=lost,
        )

    def _station(self, offset_hz: int) -> np.ndarray:
        """Return the next block of the station, or nothing when it is out of the band."""
        if abs(offset_hz) >= SAMPLE_RATE_HZ / 2:
            return np.zeros(SAMPLES_PER_BLOCK, np.complex64)
        # Only the phase of the carrier depends on the position: the rest is computed once.
        block = fm_block(offset_hz, self._stereo, self._position % PERIOD)
        turns = self._position * offset_hz % SAMPLE_RATE_HZ / SAMPLE_RATE_HZ
        return block * np.complex64(np.exp(2j * np.pi * turns))

    def _rds_phase(self) -> np.ndarray:
        """Return what the RDS adds to the phase of the station: the sum of its frequency."""
        multiplex = self._rds.multiplex(self._position, SAMPLES_PER_BLOCK)
        turns = np.cumsum(rds_signal.DEVIATION_HZ / SAMPLE_RATE_HZ * multiplex) + self._rds_turns
        self._rds_turns = turns[-1] % 1
        return np.exp(2j * np.pi * turns).astype(np.complex64)

    def close(self) -> None: ...

    def follow_commands(self) -> None:
        for command in sys.stdin:
            match command.strip().split(maxsplit=1):
                case ["station", frequency_hz]:
                    self._station_hz = int(frequency_hz)
                case ["mono"]:
                    self._stereo = False
                case ["stereo"]:
                    self._stereo = True
                case ["rds", fields]:
                    values = json.loads(fields)
                    self._rds.broadcast = values and rds_signal.Broadcast(**values)
                case ["plain", frequency_hz]:
                    self._plain_hz = int(frequency_hz)
                case ["skip", count]:
                    self._skipped = int(count)
                case ["clip", share]:
                    self._clipped_share = float(share)
                case ["unplug"]:
                    self._failure = SourceAbsent("SDR not found")
                case ["fail", message]:
                    self._failure = OSError(message)
                case ["plug"]:
                    self._failure = None
                case unknown:
                    print(f"unknown command: {unknown}", file=sys.stderr, flush=True)


if __name__ == "__main__":
    settings = Settings.from_env()
    source = StationSource()
    threading.Thread(target=source.follow_commands, daemon=True).start()
    uvicorn.run(
        create_app(settings, source),
        host=os.environ["SDRLAB_BIND_ADDRESS"],
        port=int(os.environ["SDRLAB_PORT"]),
        ws_ping_timeout=60,
        access_log=False,  # stdout belongs to the journal
    )

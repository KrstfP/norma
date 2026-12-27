"""Run SDR Lab on a scripted IQ source, driven by commands on stdin (AD-14).

Commands: "suspend" stops the samples, "resume" restarts them, "lose N" declares N lost samples,
"clip P" puts a share P of the samples (0 to 1) at full scale, on I and on Q.
"""

import os
import sys
import threading
import time

import numpy as np
import uvicorn
from sdrlab.bootstrap import Settings, create_app
from sdrlab.core.domain import IqBlock, ReceiverLimits, ReceiverSettings

SAMPLES_PER_BLOCK = 65_536
SAMPLE_RATE_HZ = 2_400_000


class ScriptedSource:
    kind = "simulated"
    limits = ReceiverLimits(24_000_000, 1_766_000_000, (0.0, 28.0))
    settings = ReceiverSettings(100_000_000, 28.0)

    def __init__(self) -> None:
        rng = np.random.default_rng(1)
        self._quiet = rng.normal(0, 30, 2 * SAMPLES_PER_BLOCK).astype("<i2")
        self._samples = self._quiet
        self._running = threading.Event()
        self._running.set()
        self._lost = 0
        self._next_block_at = 0.0

    def open(self) -> None:
        self._next_block_at = time.monotonic()

    def apply(self, settings: ReceiverSettings) -> None:
        self.settings = settings

    def clip(self, share: float) -> None:
        samples = self._quiet.copy()
        # Evenly spread, so that every part of the stream holds the same share.
        for sample in np.linspace(0, SAMPLES_PER_BLOCK, round(share * SAMPLES_PER_BLOCK), False):
            samples[2 * int(sample) : 2 * int(sample) + 2] = 32767
        self._samples = samples

    def read_block(self) -> IqBlock:
        if not self._running.is_set():
            self._running.wait()
            self._next_block_at = time.monotonic()
        self._next_block_at += SAMPLES_PER_BLOCK / SAMPLE_RATE_HZ
        time.sleep(max(0, self._next_block_at - time.monotonic()))
        lost, self._lost = self._lost, 0
        return IqBlock(
            samples=self._samples,
            sample_format="ci16_le",
            center_frequency_hz=self.settings.center_frequency_hz,
            sample_rate_hz=SAMPLE_RATE_HZ,
            gain_db=self.settings.gain_db,
            lost_samples=lost,
        )

    def close(self) -> None:
        self._running.set()

    def follow_commands(self) -> None:
        for command in sys.stdin:
            match command.split():
                case ["suspend"]:
                    self._running.clear()
                case ["resume"]:
                    self._running.set()
                case ["lose", count]:
                    self._lost = int(count)
                case ["clip", share]:
                    self.clip(float(share))


if __name__ == "__main__":
    settings = Settings.from_env()
    source = ScriptedSource()
    threading.Thread(target=source.follow_commands, daemon=True).start()
    uvicorn.run(
        create_app(settings, source),
        host=os.environ["SDRLAB_BIND_ADDRESS"],
        port=int(os.environ["SDRLAB_PORT"]),
        ws_ping_timeout=60,
        access_log=False,  # stdout belongs to the journal
    )

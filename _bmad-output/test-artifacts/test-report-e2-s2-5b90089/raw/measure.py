"""Measure the delays of story 2.2 on the simulated driver. Run with backend/.venv/bin/python."""

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "backend/tests/acceptance"))

from harness import Display, SdrLab  # noqa: E402

for command in ("unplug", "unplug silently", "fail some message", "mute"):
    failures, returns = [], []
    with SdrLab(test_dongle=True) as app, Display(app) as display:
        for _ in range(5):
            display.read(seconds=1)
            start = time.monotonic()
            app.command(command)
            display.wait_state(lambda state: state["source"]["error"] is not None, seconds=20)
            failures.append(time.monotonic() - start)
            first = display.state["source"]["error"]
            display.read(seconds=1.3)
            start = time.monotonic()
            app.command("plug")
            display.wait_state(lambda state: state["source"]["error"] is None, seconds=20)
            display.wait(lambda *_: True, seconds=1)
            returns.append(time.monotonic() - start)
    print(f"{command}: first cause {first}")
    print(f"  announced after (s, limit 5):  {[round(value, 2) for value in failures]}")
    print(f"  signal back after (s, limit 10): {[round(value, 2) for value in returns]}", flush=True)

with SdrLab(test_dongle=True, dongle_command="unplug") as app, Display(app) as display:
    display.read(seconds=2)
    start = time.monotonic()
    app.command("plug")
    line = display.wait(lambda *_: True, seconds=20)
    print(f"plugged after the start: {time.monotonic() - start:.2f} s, "
          f"{line.center_frequency_hz:.0f} Hz, {line.gain_db} dB")

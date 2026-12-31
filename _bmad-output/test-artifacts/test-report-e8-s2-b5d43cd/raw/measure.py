"""Figures behind the pass/fail tests of story 8.2, on the simulated station (no SDR)."""

import sys
import time
from itertools import pairwise
from pathlib import Path

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "backend").is_dir())
sys.path.insert(0, str(ROOT / "backend/tests/acceptance"))

from harness import Display, Listener, SdrLab, tone_dbfs  # noqa: E402
from test_radio_commands import open_radio  # noqa: E402


def separation(packets):
    (l1, r1), (l3, r3) = tone_dbfs(packets, 1000), tone_dbfs(packets, 3000)
    return f"left {l1 - r1:.1f} dB, right {r3 - l3:.1f} dB (levels {l1:.1f} and {r3:.1f} dBFS)"


with SdrLab(test_station=True) as app, Display(app) as display, Listener(app) as listener:
    open_radio(app, display)
    listener.read(seconds=5, count=20)
    print("separation at 100.0 MHz:", separation(listener.read(seconds=5, count=10)))
    packets = listener.read(seconds=10)
    gaps = [b.received_s - a.received_s for a, b in pairwise(packets)]
    missing = packets[-1].number - packets[0].number + 1 - len(packets)
    print(f"10 s: {len(packets)} packets, {missing} missing, longest wait {max(gaps) * 1e3:.0f} ms")
    app.command("skip 240777")
    packets = listener.read(seconds=3)
    gaps = [b.received_s - a.received_s for a, b in pairwise(packets)]
    print(f"240777 lost samples: longest wait {max(gaps) * 1e3:.0f} ms, then", separation(packets[-10:]))
    for command in ("unplug", "fail usb_claim_interface error -6"):
        start = time.monotonic()
        app.command(command)
        display.wait_state(lambda s: s["source"]["error"] is not None, seconds=10)
        shown = time.monotonic() - start
        late = listener.read(seconds=2)
        last = max((p.received_s for p in late), default=start) - start
        start = time.monotonic()
        app.command("plug")
        back = listener.read(seconds=15, count=1)[0].received_s - start
        print(f"{command.split()[0]}: cause after {shown:.2f} s, last packet after {last:.2f} s,"
              f" sound back {back:.2f} s after the return,", display.state["radio"])
        listener.read(seconds=5, count=20)
        print("   ", separation(listener.read(seconds=5, count=10)))
        display.wait_state(lambda s: s["source"]["error"] is None, seconds=5)
    start = time.monotonic()
    app.set_mode("spectrum")
    late = listener.read(seconds=2)
    print(f"back to spectrum: {len(late)} packets after the command, last at "
          f"{max((p.received_s for p in late), default=start) - start:.2f} s")

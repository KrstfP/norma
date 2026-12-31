"""Radio on the running application with the real SDR: python real-sdr.py STATION_HZ GAIN_DB"""

import json
import sys
import time
import types
from itertools import pairwise
from pathlib import Path

import numpy as np

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "backend").is_dir())
sys.path.insert(0, str(ROOT / "backend/tests/acceptance"))

from harness import Display, Listener, SdrLab  # noqa: E402

app = types.SimpleNamespace(port=8000, host="localhost:8000")
for name in ("request", "put", "tune", "set_mode", "set_station"):
    setattr(app, name, types.MethodType(getattr(SdrLab, name), app))
station_hz, gain_db = int(sys.argv[1]), float(sys.argv[2])
KEYS = ("source", "center_frequency_hz", "gain_db", "saturated", "lost_samples", "mode", "radio")
with Display(app) as display, Listener(app) as listener:
    display.read(seconds=2)
    print("before:", json.dumps({k: display.state[k] for k in KEYS}))
    assert display.state["source"] == {"kind": "rtlsdr", "error": None}
    print("commands:", app.set_mode("fm_radio"), app.set_station(station_hz), app.tune({"gain_db": gain_db}))
    listener.read(seconds=5, count=20)
    packets = listener.read(seconds=30)
    display.read(seconds=1)
    gaps = [b.received_s - a.received_s for a, b in pairwise(packets)]
    sound = np.concatenate([p.sound for p in packets])
    side = sound[:, 0] - sound[:, 1]
    print(f"30 s: {len(packets)} packets, {packets[-1].number - packets[0].number + 1 - len(packets)} missing,"
          f" longest wait {max(gaps) * 1e3:.0f} ms, rms {np.sqrt(np.mean(sound**2)):.3f},"
          f" left-right rms {np.sqrt(np.mean(side**2)):.3f} (1 = full scale)")
    radio = {k: display.state[k] for k in KEYS}
    print("radio:", json.dumps(radio))
    start = time.monotonic()
    print("spectrum:", app.set_mode("spectrum"))
    late = listener.read(seconds=3)
    display.read(seconds=1.5)
    print(f"{len(late)} packets after the command, last at {max((p.received_s for p in late), default=start) - start:.2f} s")
    after = {k: display.state[k] for k in KEYS}
    print("after:", json.dumps(after), "band kept:", after["center_frequency_hz"] == radio["center_frequency_hz"])

"""Measure story 2 through the network interface.

Run from backend/: PYTHONPATH=tests/acceptance uv run python <this file>
"""
import time
import numpy as np
from harness import POINTS, Display, SdrLab

STEP = 2_400_000 / POINTS

def peak(line, hz):
    near = POINTS // 2 + round((hz - line.center_frequency_hz) / STEP)
    p = near - 20 + int(np.argmax(line.levels_dbfs[near - 20:near + 21]))
    return line.frequency_hz(p) - hz, float(line.levels_dbfs[p])

def carriers(lines, label):
    for hz in (99_700_000, 100_600_000):
        got = [peak(l, hz) for l in lines]
        off, lev = zip(*got)
        print(f"{label}: {hz/1e6} MHz offset {min(off):+.0f}..{max(off):+.0f} Hz, level {min(lev)}..{max(lev)} dBFS")
    print(f"{label}: median noise {np.median([l.levels_dbfs for l in lines])} dBFS")

def timed(app, d, reached, **s):
    t = time.monotonic()
    assert app.tune(s)[0] == 200
    d.wait(reached, seconds=3)
    return (time.monotonic() - t) * 1000

false = lambda l: peak(l, 99_100_000)[1]
with SdrLab() as app, Display(app) as d:
    carriers(d.read(seconds=1), "start")
    ms = timed(app, d, lambda s, l: l.center_frequency_hz == 100_300_000, center_frequency_hz=100_300_000)
    print(f"band to 100.3 MHz: first new line after {ms:.0f} ms")
    carriers(d.read(seconds=1), "100.3 MHz")
    timed(app, d, lambda s, l: l.center_frequency_hz == 100_000_000, center_frequency_hz=100_000_000)
    ms = timed(app, d, lambda s, l: s.state["gain_db"] == 40, gain_db=40)
    print(f"gain to 40 dB: active state after {ms:.0f} ms")
    carriers(d.read(seconds=1), "40 dB")
    timed(app, d, lambda s, l: s.state["gain_db"] == 64, gain_db=64)
    lines = d.read(seconds=2)
    print(f"64 dB: saturated={d.state['saturated']}, highest within 20 points of 99.1 MHz {max(map(false, lines))} dBFS, median noise {np.median([l.levels_dbfs for l in lines])}")
    ms = timed(app, d, lambda s, l: s.state["saturated"] and false(l) > -40, gain_db=72)
    lines = d.read(seconds=1)
    print(f"72 dB: alert and false signal after {ms:.0f} ms, 99.1 MHz at {min(map(false, lines))}..{max(map(false, lines))} dBFS")
    ms = timed(app, d, lambda s, l: not s.state["saturated"] and false(l) <= -80, gain_db=28)
    lines = d.read(seconds=1)
    print(f"back to 28 dB: both gone after {ms:.0f} ms, highest near 99.1 MHz {max(map(false, lines))} dBFS")
    print("journal:", [e["event"] for e in app.journal()])
with SdrLab(test_source=True) as app, Display(app) as d:
    for share in (0.005, 0.009, 0.011, 0.02):
        app.command(f"clip {share}")
        d.read(seconds=2.2)
        print(f"{share:.1%} of samples at the stops: saturated={d.state['saturated']}")

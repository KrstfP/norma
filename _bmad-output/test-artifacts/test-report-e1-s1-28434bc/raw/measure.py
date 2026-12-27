"""Measure the reference signal and the blocked-browser run through the public interface.

Run from backend/: PYTHONPATH=tests/acceptance uv run python <this file>
"""

from itertools import pairwise

import numpy as np
from harness import Display, SdrLab
from test_slow_browser import MAX_OLD_LINES, blocked_browser_run

with SdrLab() as app, Display(app) as page:
    lines = page.read(seconds=10)
print(f"lines in 10 s: {len(lines)}")
for target, level in ((100.6e6, -40), (99.7e6, -60)):
    freq = lines[0].frequency_hz(np.arange(2048))
    near = np.flatnonzero(abs(freq - target) < 50e3)
    peaks = [near[np.argmax(line.levels_dbfs[near])] for line in lines]
    errors = [freq[p] - target for p in peaks]
    levels = [line.levels_dbfs[p] for line, p in zip(lines, peaks, strict=True)]
    print(
        f"{target / 1e6} MHz: offset {min(errors):+.0f} to {max(errors):+.0f} Hz, "
        f"level {min(levels)} to {max(levels)} dBFS (expected {level})"
    )
others = np.ones(2048, bool)
for target in (100.6e6, 99.7e6):
    others &= abs(freq - target) > 10e3
print(f"highest level beyond 10 kHz of a carrier: {max(l.levels_dbfs[others].max() for l in lines)} dBFS")
run = blocked_browser_run()
gap = max(b.received_s - a.received_s for a, b in pairwise(run.active))
print(f"active browser: {len(run.active)} lines in 35 s, longest gap {gap * 1000:.0f} ms")
age = max(line.age_s for line in run.after_block[MAX_OLD_LINES:])
print(f"blocked browser back: oldest line after the first {MAX_OLD_LINES}: {age * 1000:.0f} ms")
print("samples_lost entries:", sum(e["event"] == "samples_lost" for e in run.journal))

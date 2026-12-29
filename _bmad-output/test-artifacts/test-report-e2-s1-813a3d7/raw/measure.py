"""Measure the figures of the report. Run from backend/: python <this file>"""

import sys
import time

sys.path.insert(0, "tests/acceptance")
import numpy as np
from harness import Display, SdrLab

with SdrLab(test_dongle=True) as app, Display(app) as display:
    for hz in (98_850_400, 99_999_000, 100_600_000, 101_150_700):
        app.command(f"carrier {hz}")
        display.read(seconds=0.5)
        lines = display.read(seconds=1)
        peaks = [line.frequency_hz(int(np.argmax(line.levels_dbfs))) for line in lines]
        worst = max(abs(p - hz) for p in peaks)
        print(f"carrier {hz} Hz: worst error {worst:.0f} Hz on {len(lines)} lines")
    app.command("drop 0.01")
    start = time.time()
    display.read(seconds=60)
    app.command("drop 0")
    display.read(seconds=6)
    real, shown = app.dongle("lost")[-1], display.state["lost_samples"]
    journal = sum(entry["count"] for entry in app.journal("samples_lost"))
    print(f"losses: real {real}, shown {shown} ({shown / real - 1:+.2%}), journal {journal}")
    print("display_interrupted:", len(app.journal("display_interrupted")))

"""Watch the running radio without changing any setting: python hour.py MINUTES

One line per minute: CPU and memory of the application, lost samples, sound packets, state.
It adds one display and one sound connection to those of the sponsor's browser.
"""

import os
import subprocess
import sys
import threading
import time
import types
from datetime import UTC, datetime
from pathlib import Path

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "backend").is_dir())
sys.path.insert(0, str(ROOT / "backend/tests/acceptance"))

from harness import Display, Listener  # noqa: E402

SAMPLE_HZ = 2_400_000
CUT_S = 0.5  # a wait longer than this between two packets is counted as a cut
minutes = int(sys.argv[1])
app = types.SimpleNamespace(port=8000, host="localhost:8000")
top = subprocess.run(["docker", "top", "sdrlab", "-o", "pid"], capture_output=True, text=True, check=True)
pid = top.stdout.split()[1]


def cpu_s() -> float:
    fields = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
    return (int(fields[11]) + int(fields[12])) / os.sysconf("SC_CLK_TCK")


def rss_mb() -> float:
    status = Path(f"/proc/{pid}/status").read_text()
    return int(status.split("VmRSS:")[1].split()[0]) / 1024


def available_mb() -> float:
    return int(Path("/proc/meminfo").read_text().split("MemAvailable:")[1].split()[0]) / 1024


def machine() -> str:
    temp = int(Path("/sys/class/thermal/thermal_zone0/temp").read_text()) / 1000
    fan = next(Path("/sys/class/hwmon").glob("*/fan1_input")).read_text().strip()
    throttled = subprocess.run(["vcgencmd", "get_throttled"], capture_output=True, text=True).stdout.strip()
    return f"{temp:.1f} C, fan {fan} rpm, {throttled}"


with Display(app) as display, Listener(app) as listener:
    display.read(seconds=2)
    listener.read(seconds=2)
    print("start:", datetime.now(UTC).isoformat(), "state:", display.state, flush=True)
    assert display.state["source"] == {"kind": "rtlsdr", "error": None}, "the SDR is not working"
    assert display.state["mode"] == "fm_radio", "the radio is not playing"
    first_lost, first_cpu, start = display.state["lost_samples"], cpu_s(), time.monotonic()
    last = None  # last packet
    packets_total = missing_total = cuts_total = 0
    longest_total = peak_rss = 0.0
    lost = first_lost
    for minute in range(1, minutes + 1):
        cpu, began, heard = cpu_s(), time.monotonic(), []
        seen = len(display.states)
        reader = threading.Thread(target=lambda: heard.extend(listener.read(seconds=60)))
        reader.start()
        display.read(seconds=60)
        reader.join()
        if not reader.is_alive() and not heard:
            print(f"{minute:3d} min: no sound at all", flush=True)
        missing = cuts = 0
        longest = 0.0
        for packet in heard:
            if last is not None:
                missing += max(0, packet.number - last.number - 1)
                wait = packet.received_s - last.received_s
                longest = max(longest, wait)
                cuts += wait > CUT_S
            last = packet
        errors = [s["source"]["error"] for s in display.states[seen:] if s["source"]["error"]]
        now_lost = display.state["lost_samples"]
        rss = rss_mb()
        load = 100 * (cpu_s() - cpu) / (time.monotonic() - began)
        print(
            f"{minute:3d} min: cpu {load:.1f} % of a core, rss {rss:.0f} MB, available {available_mb():.0f} MB,"
            f" lost {now_lost - lost}, packets {len(heard)}, missing {missing}, cuts {cuts},"
            f" longest wait {longest * 1e3:.0f} ms, {machine()}, radio {display.state['radio']},"
            f" gain {display.state['gain_db']}, errors {errors}",
            flush=True,
        )
        packets_total += len(heard)
        missing_total += missing
        cuts_total += cuts
        longest_total, peak_rss, lost = max(longest_total, longest), max(peak_rss, rss), now_lost
        del display.states[:-1]
    seconds = time.monotonic() - start
    total = lost - first_lost
    print(
        f"end: {datetime.now(UTC).isoformat()}, {seconds:.0f} s: cpu {100 * (cpu_s() - first_cpu) / seconds:.1f} %"
        f" of a core, peak rss {peak_rss:.0f} MB, lost {total} samples = {100 * total / (seconds * SAMPLE_HZ):.4f} %,"
        f" packets {packets_total}, missing {missing_total}, cuts {cuts_total}, longest wait {longest_total * 1e3:.0f} ms"
    )

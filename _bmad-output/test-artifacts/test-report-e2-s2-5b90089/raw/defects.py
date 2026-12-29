"""Introduce defects one by one in temporary copies of the product, and run the matching test.

Run with backend/.venv/bin/python, from anywhere. The product itself is never changed.
"""

import os
import shutil
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
COPIES = Path(tempfile.mkdtemp())
RTL = "backend/src/sdrlab/adapters/outbound/rtlsdr/__init__.py"
CLOCK = "backend/src/sdrlab/adapters/outbound/rtlsdr/clock.py"
OBSERVE = "backend/src/sdrlab/core/usecases/observe_spectrum.py"
TUNE = "backend/src/sdrlab/core/usecases/tune_receiver.py"
DISPLAYS = "backend/src/sdrlab/adapters/inbound/web/displays.py"
MESSAGES = "backend/src/sdrlab/adapters/inbound/web/messages.py"
APP = "frontend/src/App.tsx"
BANNER = "frontend/src/components/Banner.tsx"
VIEW = "frontend/src/components/SignalView.tsx"

# name, file, former text, new text, test
DEFECTS = [
    ("never-retries", OBSERVE, "self._opened or self._open()", "self._opened", "api_001"),
    ("absent-is-failed", MESSAGES, '"absent" if failure.absent else "failed"', '"failed"', "api_001"),
    ("reworded-message", OBSERVE, "str(error) or type(error).__name__", '"SDR error"', "api_001"),
    ("limits-before-line", DISPLAYS, "self._source.limits if line else None", "{}", "api_001"),
    ("silence-10-s", RTL, "STALL_S = 3.0", "STALL_S = 10.0", "api_002"),
    ("back-when-opened", OBSERVE, "        return True\n", '        self.failure = None\n        return True\n', "api_002"),
    ("silent-unplug-late", RTL, "STALL_S = 3.0", "STALL_S = 5.5", "api_003"),
    ("reception-fixed", DISPLAYS, "        self._reception += 1\n", "", "api_003"),
    ("command-accepted", TUNE, "            if not self._is_available():\n                raise SourceUnavailable\n", "", "api_001"),
    ("start-settings-back", RTL, 'last = getattr(self, "settings", None)', "last = None", "api_005"),
    ("dongle-not-closed", RTL, "            self._dongle.close()  # it", "            pass  # it", "api_005"),
    ("retry-every-15-s", OBSERVE, "RETRY_INTERVAL_S = 1.0", "RETRY_INTERVAL_S = 15.0", "api_005"),
    ("no-settling-at-opening", RTL, "self._clean_from = SETTLING_S * dongle.sample_rate_hz", "self._clean_from = 0", "api_005"),
    ("second-cause-ignored", OBSERVE, "or failure == self.failure:", "or self.failure:", "api_006"),
    ("event-at-each-attempt", OBSERVE, "or failure == self.failure:", "or False:", "api_007"),
    ("no-return-event", OBSERVE, '                self._journal.write("source_available")\n', "", "api_007"),
    ("absence-is-loss", RTL, "            self._clock = StreamClock(dongle.sample_rate_hz)\n", '            if hasattr(self, "_clock"):\n                self._lost += round(30 * dongle.sample_rate_hz)\n            self._clock = StreamClock(dongle.sample_rate_hz)\n', "api_009"),
    ("total-reset", OBSERVE, "        self._losses.report()\n        with", "        self._losses.report()\n        self._losses.total = 0\n        with", "api_009"),
    ("ui-no-advice", APP, "Vérifie que la clé est branchée au Raspberry Pi.", "", "E2E-001"),
    ("ui-always-not-found", APP, 'if (error.code !== "absent") return <p>{error.message}</p>;', "", "E2E-002"),
    ("ui-picture-stays", APP, 'linked && error ? "invisible" : ""', '""', "E2E-003"),
    ("ui-controls-active", APP, "const live = linked && !error;", "const live = linked;", "E2E-003"),
    # Survives: two other guards of the product still stop the gesture, so nothing changes.
    ("ui-drag-active", VIEW, "if (!live || !receiver || event.button", "if (!receiver || event.button", "E2E-004"),
    ("ui-palette-active", BANNER, "        <NativeSelect\n          disabled={!live || !receiver}", "        <NativeSelect\n          disabled={!receiver}", "E2E-003"),
    ("ui-history-kept", APP, "if (received.source.error || received.reception !== reception.current) view.current!.clear();", "", "E2E-006"),
    ("ui-cause-before-link", APP, "STATUS_MESSAGES[status] ?? (error && <SourceProblem error={error} />)", "error ? <SourceProblem error={error} /> : STATUS_MESSAGES[status]", "E2E-007"),
]


def run(defect: tuple[str, str, str, str, str]) -> str:
    name, file, former, new, test = defect
    copy = COPIES / name
    ignored = shutil.ignore_patterns(
        ".venv", "node_modules", "dist", "test-results", "playwright-report", "*cache*"
    )
    for part in ("backend", "frontend"):
        shutil.copytree(ROOT / part, copy / part, ignore=ignored)
    os.symlink(ROOT / "backend/.venv", copy / "backend/.venv")
    os.symlink(ROOT / "frontend/node_modules", copy / "frontend/node_modules")
    text = (copy / file).read_text()
    if text.count(former) != 1:
        return f"INVALID  {name}: the text to replace occurs {text.count(former)} times"
    (copy / file).write_text(text.replace(former, new))
    env = os.environ | {"PYTHONPATH": str(copy / "backend/src")}
    if test.startswith("E2E"):
        folder = copy / "frontend"
        subprocess.run(["npx", "vite", "build"], cwd=folder, env=env, capture_output=True, check=True)
        command = ["npx", "playwright", "test", "sdr-recovery", "-g", test, "--reporter=line"]
    else:
        folder = copy / "backend"
        python = str(folder / ".venv/bin/python")
        command = [python, "-m", "pytest", "-q", "-p", "no:cacheprovider"]
        command += ["tests/acceptance/test_sdr_recovery.py", "-k", test]
    result = subprocess.run(command, cwd=folder, env=env, capture_output=True, text=True)
    output = (result.stdout + result.stderr).splitlines()
    errors = [line.strip() for line in output if line.startswith("E  ") or "Error:" in line]
    verdict = "DETECTED" if result.returncode == 1 else f"SURVIVED ({result.returncode})"
    return f"{verdict} {name} [{test}] {' '.join(errors[:1])[:160]}"


try:
    with ThreadPoolExecutor(3) as pool:
        for line in pool.map(run, DEFECTS):
            print(line, flush=True)
finally:
    shutil.rmtree(COPIES)

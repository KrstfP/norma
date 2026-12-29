"""Introduce defects one by one in temporary copies of the product, and run the matching test.

Run with backend/.venv/bin/python, from anywhere. The product itself is never changed.
"""
import os, pathlib, shutil, subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor
W=pathlib.Path("/workspace"); S=pathlib.Path(tempfile.mkdtemp())
R="backend/src/sdrlab/adapters/outbound/rtlsdr/__init__.py"; C="backend/src/sdrlab/adapters/outbound/rtlsdr/clock.py"
SAT="backend/src/sdrlab/core/domain/saturation.py"; IQ="backend/src/sdrlab/core/domain/iq.py"; WEB="backend/src/sdrlab/adapters/inbound/web/receiver.py"
OBS="backend/src/sdrlab/core/usecases/observe_spectrum.py"
B="frontend/src/components/Banner.tsx"; A="frontend/src/App.tsx"
M=[
("start-gain",R,"self.limits.gains_db[0]","self.limits.gains_db[-1]","001"),
("start-band",R,"START_FREQUENCY_HZ = 100_000_000","START_FREQUENCY_HZ = 100_100_000","001"),
("iq-swapped",IQ,"values[0::2] + 1j * values[1::2]","values[1::2] + 1j * values[0::2]","002"),
("losses-ignored",C,"        return lost\n","        return 0\n","003"),
("losses-times-1.2",C,"        return lost\n","        return round(1.2 * lost)\n","003"),
("late-is-lost",C,"WINDOW_S = 2.0","WINDOW_S = 0.1","004"),
("wrong-limits",WEB,"low, high = _mhz(limits.min_center_frequency_hz), _mhz(limits.max_center_frequency_hz)","low, high = 24, 1766","006"),
("gain-not-sent",R,"gain_db = self._dongle.set_gain(settings.gain_db)","gain_db = settings.gain_db","007"),
("asked-shown",R,"active = ReceiverSettings(frequency_hz, active.gain_db)","active = ReceiverSettings(settings.center_frequency_hz, active.gain_db)","008"),
("no-discard",R,"if self._changing or self._clock.position - count < self._clean_from:","if False:","009"),
("late-samples-kept",R,"return self._clock.position_at(self._monotonic() + SETTLING_S)","return self._clock.position","009"),
("no-settling",R,"SETTLING_S = 0.02","SETTLING_S = 0.0","009"),
("discard-is-loss",R,"                self._restarted = True\n","                self._restarted = True\n                self._lost += count\n","009"),
("refusal-message",R,"SettingRefused(str(refusal))",'SettingRefused("La SDR refuse.")',"010"),
("refusal-keeps-new",R,"            active = former\n","            active = settings\n","010"),
("no-restore",R,"            self._restore(former)\n","","010"),
("threshold-low",SAT,"SATURATED_SHARE = 0.01","SATURATED_SHARE = 0.004","011"),
("threshold-high",SAT,"SATURATED_SHARE = 0.01","SATURATED_SHARE = 0.03","011"),
("ui-label",B,'rtlsdr: "SDR détectée"','rtlsdr: "SDR"',"E2E-001"),
("ui-count",B,"COUNT.format(receiver.lost_samples)","0","E2E-002"),
("total-is-last-loss",OBS,"        self.total += count\n","        self.total = count or self.total\n","E2E-002"),
("ui-refusal-hidden",A,'"frequency_out_of_range", "setting_refused"','"frequency_out_of_range"',"E2E-006"),
]
def run(m):
    name,f,a,b,t=m; d=S/name; shutil.rmtree(d,ignore_errors=True)
    ig=shutil.ignore_patterns(".venv","node_modules","dist","test-results","playwright-report","__pycache__",".pytest_cache")
    for x in ("backend","frontend"): shutil.copytree(W/x,d/x,ignore=ig)
    os.symlink(W/"backend/.venv",d/"backend/.venv"); os.symlink(W/"frontend/node_modules",d/"frontend/node_modules")
    p=d/f; s=p.read_text(); assert s.count(a)==1,(name,s.count(a)); p.write_text(s.replace(a,b))
    env=os.environ|{"PYTHONPATH":str(d/"backend/src")}
    if t.startswith("E2E"):
        subprocess.run(["npx","vite","build"],cwd=d/"frontend",env=env,capture_output=True,check=True)
        cmd=["npx","playwright","test","sdr","-g",t,"--reporter=line","--timeout=20000"]; cwd=d/"frontend"
    else:
        cmd=[str(d/"backend/.venv/bin/python"),"-m","pytest","-q","-p","no:cacheprovider","tests/acceptance/test_sdr.py","-k",f"api_{t}"]; cwd=d/"backend"
    r=subprocess.run(cmd,cwd=cwd,env=env,capture_output=True,text=True)
    (d/"out.txt").write_text(r.stdout+r.stderr)
    err=[l for l in (r.stdout+r.stderr).splitlines() if l.startswith("E  ") or "Error:" in l][:1]
    return f"{'DETECTED' if r.returncode else 'SURVIVED'} {name} [{t}] {err}"
with ThreadPoolExecutor(5) as ex:
    for line in ex.map(run,M): print(line,flush=True)

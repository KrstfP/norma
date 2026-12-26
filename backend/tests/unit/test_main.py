import subprocess
import sys

FAILING_SOURCE = """
import sdrlab.bootstrap as bootstrap
from sdrlab.__main__ import main

class Unplugged(bootstrap.SimulatedSource):
    def read_block(self):
        raise OSError("unplugged")

bootstrap.SimulatedSource = Unplugged
main()
"""


def test_a_failure_ends_the_process_with_an_error(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("SDRLAB_PORT", "0")
    monkeypatch.setenv("SDRLAB_STATIC_DIR", str(tmp_path))
    result = subprocess.run(
        [sys.executable, "-c", FAILING_SOURCE], capture_output=True, text=True, timeout=20
    )
    assert "unplugged" in result.stderr
    assert result.returncode == 1

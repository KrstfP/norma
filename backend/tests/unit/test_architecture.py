import os
import shutil
import subprocess
import sysconfig
from pathlib import Path

BACKEND = Path(__file__).parents[2]


def lint_imports(folder: Path) -> subprocess.CompletedProcess[str]:
    lint = Path(sysconfig.get_path("scripts")) / "lint-imports"
    env = os.environ | {"PYTHONPATH": str(folder / "src")}
    return subprocess.run([lint, "--no-cache"], cwd=folder, env=env, capture_output=True, text=True)


def test_int_001_the_core_cannot_import_an_adapter(tmp_path: Path) -> None:
    shutil.copytree(BACKEND / "src", tmp_path / "src")
    shutil.copy(BACKEND / "pyproject.toml", tmp_path)
    assert lint_imports(tmp_path).returncode == 0
    with (tmp_path / "src/sdrlab/core/domain/iq.py").open("a") as module:
        module.write("\nimport sdrlab.adapters.outbound.simulated\n")
    result = lint_imports(tmp_path)
    assert result.returncode != 0
    assert "BROKEN" in result.stdout

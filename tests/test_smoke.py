# tests/test_smoke.py
"""Smoke tests for the tqa scaffold (SP-0)."""
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_import():
    """tqa package must be importable and expose the correct version string."""
    import tqa  # noqa: PLC0415
    assert tqa.__version__ == "0.1.0"


def test_help():
    """main.py --help must exit 0 and include 'usage' in stdout."""
    main_py = PROJECT_ROOT / "main.py"
    result = subprocess.run(
        [sys.executable, str(main_py), "--help"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, (
        f"main.py --help exited with code {result.returncode}.\n"
        f"stdout: {result.stdout}\nstderr: {result.stderr}"
    )
    assert "usage" in result.stdout.lower(), (
        f"'usage' not found in stdout:\n{result.stdout}"
    )

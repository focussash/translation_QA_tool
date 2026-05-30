"""tqa — EN→ZH Translation QA Tool entry point."""
import sys
from pathlib import Path

# When run directly as a script (not installed), ensure the src layout is on
# the path so that 'import tqa' resolves correctly.
_SRC = Path(__file__).resolve().parent / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from tqa.cli import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())

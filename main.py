"""Source entry point: run Net Info without installing the package."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from net_info.app import main  # noqa: E402

if __name__ == "__main__":
    main()

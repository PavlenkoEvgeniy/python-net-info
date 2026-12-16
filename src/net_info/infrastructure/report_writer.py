"""Write report text to the filesystem."""

from __future__ import annotations

from pathlib import Path


class FileReportWriter:
    """UTF-8 writer with LF line endings."""

    def write(self, path: Path, text: str) -> None:
        target = Path(path)
        with open(target, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)

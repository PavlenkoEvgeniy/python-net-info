"""Ports implemented by infrastructure adapters."""

from __future__ import annotations

from pathlib import Path
from typing import Optional, Protocol

from ..domain.models import CollectionResult
from ..domain.release import Release


class NetworkCollector(Protocol):
    """Collects one network snapshot from the host."""

    def collect(self) -> CollectionResult:
        """Collect the current network state."""
        ...


class ReportWriter(Protocol):
    """Writes rendered report text to a destination."""

    def write(self, path: Path, text: str) -> None:
        """Write ``text`` to ``path``."""
        ...


class ReleaseFeed(Protocol):
    """Fetches the latest published release metadata."""

    def latest_release(self) -> Optional[Release]:
        """Return the latest release, or None when metadata is malformed."""
        ...

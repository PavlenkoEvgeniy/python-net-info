"""Use case: export a snapshot as a TXT report."""

from __future__ import annotations

from pathlib import Path
from typing import Sequence

from .. import __version__
from ..domain.models import CollectionNote, NetworkSnapshot
from .ports import ReportWriter
from .report import render_txt_report


class ExportTxtReport:
    """Render a snapshot and write it through the report writer port."""

    def __init__(self, writer: ReportWriter, app_version: str = __version__) -> None:
        self._writer = writer
        self._app_version = app_version

    def execute(
        self,
        snapshot: NetworkSnapshot,
        notes: Sequence[CollectionNote],
        destination: Path,
    ) -> Path:
        """Write the report to ``destination`` and return the path."""
        text = render_txt_report(snapshot, notes, self._app_version)
        self._writer.write(destination, text)
        return destination

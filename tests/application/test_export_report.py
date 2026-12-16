from pathlib import Path

from net_info.application.export_report import ExportTxtReport


class RecordingWriter:
    def __init__(self):
        self.calls = []

    def write(self, path: Path, text: str) -> None:
        self.calls.append((path, text))


def test_export_renders_and_writes(tmp_path, sample_snapshot, sample_notes):
    writer = RecordingWriter()
    use_case = ExportTxtReport(writer, app_version="7.7.7")
    destination = tmp_path / "report.txt"
    result = use_case.execute(sample_snapshot, sample_notes, destination)
    assert result == destination
    assert len(writer.calls) == 1
    path, text = writer.calls[0]
    assert path == destination
    assert "Net Info 7.7.7" in text
    assert "[Connections] access denied" in text


def test_export_uses_package_version_by_default(tmp_path, sample_snapshot):
    from net_info import __version__

    writer = RecordingWriter()
    ExportTxtReport(writer).execute(sample_snapshot, (), tmp_path / "r.txt")
    assert f"Net Info {__version__}" in writer.calls[0][1]

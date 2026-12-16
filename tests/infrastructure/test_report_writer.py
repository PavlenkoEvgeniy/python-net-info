import pytest

from net_info.infrastructure.report_writer import FileReportWriter


def test_write_utf8_with_lf(tmp_path):
    path = tmp_path / "report.txt"
    FileReportWriter().write(path, "строка 1\nстрока 2\n")
    data = path.read_bytes()
    assert data == "строка 1\nстрока 2\n".encode("utf-8")
    assert b"\r\n" not in data

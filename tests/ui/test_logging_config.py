import logging
from logging.handlers import RotatingFileHandler

from net_info.ui.logging_config import setup_logging


def test_setup_logging_writes_rotating_file(tmp_path):
    path = tmp_path / "logs" / "app.log"
    setup_logging(logging.INFO, str(path))
    logger = logging.getLogger("net_info.test_logging")
    logger.info("hello file")
    for handler in logging.getLogger().handlers:
        handler.flush()
    assert "hello file" in path.read_text(encoding="utf-8")
    assert any(isinstance(h, RotatingFileHandler) for h in logging.getLogger().handlers)
    logging.shutdown()


def test_setup_logging_without_file_uses_stderr():
    setup_logging(logging.INFO, None)
    handlers = logging.getLogger().handlers
    assert len(handlers) == 1
    assert isinstance(handlers[0], logging.StreamHandler)
    assert not isinstance(handlers[0], RotatingFileHandler)
    logging.shutdown()


def test_setup_logging_falls_back_when_file_unavailable(tmp_path):
    blocked = tmp_path / "blocked"
    blocked.write_text("file, not directory", encoding="utf-8")
    setup_logging(logging.INFO, str(blocked / "app.log"))
    handlers = logging.getLogger().handlers
    assert len(handlers) == 1
    assert not isinstance(handlers[0], RotatingFileHandler)
    logging.shutdown()

"""Application logging configuration."""

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import List, Optional

LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s: %(message)s"
MAX_LOG_BYTES = 1_000_000


def setup_logging(level: int = logging.INFO, log_file: Optional[str] = None) -> None:
    """Configure root logging to a rotating file or stderr."""
    handlers: List[logging.Handler] = []
    if log_file:
        try:
            path = Path(log_file)
            path.parent.mkdir(parents=True, exist_ok=True)
            handlers.append(
                RotatingFileHandler(
                    path,
                    maxBytes=MAX_LOG_BYTES,
                    backupCount=1,
                    encoding="utf-8",
                )
            )
        except OSError:
            pass
    if not handlers:
        handlers.append(logging.StreamHandler())
    logging.basicConfig(level=level, handlers=handlers, format=LOG_FORMAT, force=True)

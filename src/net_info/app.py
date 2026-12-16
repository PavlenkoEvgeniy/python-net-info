"""Application bootstrap: logging, dependency composition, and main loop."""

from __future__ import annotations

import logging
import sys
import tkinter as tk
from pathlib import Path
from typing import Optional

from . import __version__
from .application.check_for_updates import CheckForUpdates
from .application.collect_snapshot import CollectNetworkSnapshot
from .application.export_report import ExportTxtReport
from .config import config
from .domain.release import PlatformTarget
from .infrastructure.github_release_feed import GitHubReleaseFeed
from .infrastructure.platform_info import current_target, linux_package_kind
from .infrastructure.report_writer import FileReportWriter
from .infrastructure.settings_store import SettingsStore, default_settings_path
from .infrastructure.system_collector import SystemNetworkCollector
from .ui.logging_config import setup_logging
from .ui.main_window import MainWindow

logger = logging.getLogger(__name__)


def default_log_file() -> Path:
    """Log next to the settings file in the platform config directory."""
    return default_settings_path().parent / "app.log"


def build_check_for_updates(feed=None) -> CheckForUpdates:
    """Compose the update use case for the running platform."""
    target = current_target()
    package_kind = (
        linux_package_kind() if target is PlatformTarget.LINUX else None
    )
    return CheckForUpdates(
        feed if feed is not None else GitHubReleaseFeed(),
        current_version=__version__,
        target=target,
        package_kind=package_kind,
    )


def main() -> None:
    """Application entry point."""
    log_file = str(default_log_file())
    setup_logging(logging.INFO, log_file)
    logger.info(
        "Starting %s %s (Python %s, Tk %s, log %s)",
        config.name,
        __version__,
        sys.version.split()[0],
        tk.TkVersion,
        log_file,
    )
    root = tk.Tk()
    store = SettingsStore(default_settings_path())
    MainWindow(
        root,
        CollectNetworkSnapshot(SystemNetworkCollector()),
        ExportTxtReport(FileReportWriter()),
        build_check_for_updates(),
        store,
    )
    root.mainloop()

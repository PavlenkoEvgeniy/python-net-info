"""Persist application preferences as a small atomic JSON file."""

from __future__ import annotations

import json
import os
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Optional

from ..config import config

SETTINGS_VERSION = 1


@dataclass(frozen=True)
class Settings:
    """User preferences persisted between launches."""

    language: Optional[str] = None
    check_updates: bool = True


def default_settings_path(
    platform: Optional[str] = None,
    environ: Optional[Mapping[str, str]] = None,
    home: Optional[Path] = None,
) -> Path:
    """Return the platform-specific settings file path."""
    platform_name = sys.platform if platform is None else platform
    env = os.environ if environ is None else environ
    home_path = Path.home() if home is None else Path(home)
    if platform_name.startswith("win"):
        base = Path(env.get("APPDATA") or (home_path / "AppData" / "Roaming"))
    elif platform_name == "darwin":
        base = home_path / "Library" / "Application Support"
    else:
        base = Path(env.get("XDG_CONFIG_HOME") or (home_path / ".config"))
    return base / config.settings_dir_name / "settings.json"


class SettingsStore:
    """Load and save settings with per-field validation."""

    def __init__(self, path: Path) -> None:
        self._path = Path(path)

    @property
    def path(self) -> Path:
        """Path of the settings file."""
        return self._path

    def load(self) -> Settings:
        """Read settings; corrupt files and invalid fields fall back to defaults."""
        try:
            data = json.loads(self._path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return Settings()
        if not isinstance(data, dict):
            return Settings()
        language = data.get("language")
        if not isinstance(language, str) or language not in config.supported_languages:
            language = None
        check_updates = data.get("check_updates")
        if not isinstance(check_updates, bool):
            check_updates = config.default_check_updates
        return Settings(language=language, check_updates=check_updates)

    def save(self, settings: Settings) -> None:
        """Write settings atomically as UTF-8 JSON."""
        self._path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "version": SETTINGS_VERSION,
            "language": settings.language,
            "check_updates": bool(settings.check_updates),
        }
        handle_fd, tmp_name = tempfile.mkstemp(
            prefix="settings-", suffix=".tmp", dir=str(self._path.parent)
        )
        try:
            with os.fdopen(handle_fd, "w", encoding="utf-8") as handle:
                json.dump(payload, handle, indent=2, sort_keys=True)
                handle.write("\n")
            os.replace(tmp_name, self._path)
        except BaseException:
            try:
                os.unlink(tmp_name)
            except OSError:
                pass
            raise

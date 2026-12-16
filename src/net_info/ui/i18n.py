"""Interface language catalogs and translation helper."""

from __future__ import annotations

import json
import locale
import os
from pathlib import Path
from typing import Dict, Mapping, Optional, Tuple

from ..config import SUPPORTED_LANGUAGES

LOCALES_DIR = Path(__file__).resolve().parent / "locales"

_CATALOGS: Dict[str, Dict[str, str]] = {}
_current_language = "en"

LANGUAGE_NAMES: Tuple[Tuple[str, str], ...] = (
    ("en", "English"),
    ("ru", "Русский"),
)


def _load_catalog(language: str) -> Dict[str, str]:
    if language in _CATALOGS:
        return _CATALOGS[language]
    path = LOCALES_DIR / f"{language}.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        data = {}
    catalog = data if isinstance(data, dict) else {}
    _CATALOGS[language] = catalog
    return catalog


def _language_from_locale(value: str) -> str:
    return "ru" if value.lower().startswith("ru") else "en"


def detect_system_language(environ: Optional[Mapping[str, str]] = None) -> str:
    """Pick a supported interface language from the OS locale."""
    env = os.environ if environ is None else environ
    for key in ("LC_ALL", "LC_MESSAGES", "LANG"):
        value = env.get(key)
        if value:
            return _language_from_locale(value)
    try:
        value = locale.getlocale()[0] or ""
    except Exception:
        value = ""
    return _language_from_locale(value)


def set_language(language: str) -> str:
    """Activate a supported language, falling back to English."""
    global _current_language
    _current_language = language if language in SUPPORTED_LANGUAGES else "en"
    return _current_language


def current_language() -> str:
    """Return the active interface language code."""
    return _current_language


def tr(key: str, **kwargs: object) -> str:
    """Translate a symbolic message key, falling back to English then the key."""
    catalog = _load_catalog(_current_language)
    if key in catalog:
        template = catalog[key]
    else:
        template = _load_catalog("en").get(key, key)
    if not kwargs:
        return template
    try:
        return template.format(**kwargs)
    except (KeyError, IndexError, ValueError):
        return template

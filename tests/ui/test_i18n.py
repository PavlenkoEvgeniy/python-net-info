import json
import re
from pathlib import Path

import pytest

from net_info.ui import i18n

PLACEHOLDER_RE = re.compile(r"\{([a-zA-Z_][a-zA-Z0-9_]*)\}")


def _catalog(language: str) -> dict:
    path = Path(i18n.LOCALES_DIR) / f"{language}.json"
    return json.loads(path.read_text(encoding="utf-8"))


def test_catalogs_have_identical_keys_and_placeholders():
    en = _catalog("en")
    ru = _catalog("ru")
    assert set(en) == set(ru)
    for key in en:
        assert set(PLACEHOLDER_RE.findall(en[key])) == set(
            PLACEHOLDER_RE.findall(ru[key])
        ), key


def test_translate_formats_and_switches_language():
    i18n.set_language("en")
    assert i18n.tr("menu.file") == "File"
    assert i18n.current_language() == "en"
    assert i18n.tr("about.version", version="1.2.3") == "Version 1.2.3"
    i18n.set_language("ru")
    assert i18n.current_language() == "ru"
    assert i18n.tr("menu.file") == "Файл"
    assert i18n.tr("about.version", version="1.2.3") == "Версия 1.2.3"
    assert i18n.set_language("de") == "en"
    assert i18n.current_language() == "en"


def test_translate_falls_back_to_english_then_key(monkeypatch):
    monkeypatch.setattr(
        i18n,
        "_CATALOGS",
        {"en": {"only.en": "English", "bad": "Hi {name}"}, "ru": {"only.ru": "Русский"}},
    )
    i18n.set_language("ru")
    assert i18n.tr("only.en") == "English"
    assert i18n.tr("only.ru") == "Русский"
    assert i18n.tr("missing.key") == "missing.key"
    assert i18n.tr("only.en", extra="x") == "English"
    i18n.set_language("en")
    assert i18n.tr("bad", extra="x") == "Hi {name}"


def test_load_catalog_handles_missing_and_invalid_files(tmp_path, monkeypatch):
    locales = tmp_path / "locales"
    locales.mkdir()
    (locales / "bad.json").write_text("{broken", encoding="utf-8")
    (locales / "list.json").write_text("[1, 2]", encoding="utf-8")
    (locales / "ok.json").write_text('{"a": "b"}', encoding="utf-8")
    monkeypatch.setattr(i18n, "LOCALES_DIR", locales)
    monkeypatch.setattr(i18n, "_CATALOGS", {})
    assert i18n._load_catalog("missing") == {}
    assert i18n._load_catalog("bad") == {}
    assert i18n._load_catalog("list") == {}
    assert i18n._load_catalog("ok") == {"a": "b"}
    assert i18n._load_catalog("ok") == {"a": "b"}


def test_detect_system_language_from_environment():
    assert i18n.detect_system_language({"LC_ALL": "ru_RU.UTF-8"}) == "ru"
    assert i18n.detect_system_language({"LC_MESSAGES": "ru_RU.UTF-8", "LANG": "en_US"}) == "ru"
    assert i18n.detect_system_language({"LANG": "ru_RU.UTF-8"}) == "ru"
    assert i18n.detect_system_language({"LANG": "en_US.UTF-8"}) == "en"
    assert i18n.detect_system_language({"LANG": "de_DE.UTF-8"}) == "en"


def test_detect_system_language_falls_back_to_locale(monkeypatch):
    def fake_getlocale():
        return ("ru_RU", "UTF-8")

    monkeypatch.setattr(i18n.locale, "getlocale", fake_getlocale)
    assert i18n.detect_system_language({}) == "ru"

    monkeypatch.setattr(i18n.locale, "getlocale", lambda: (None, None))
    assert i18n.detect_system_language({}) == "en"

    def broken_getlocale():
        raise ValueError("broken locale")

    monkeypatch.setattr(i18n.locale, "getlocale", broken_getlocale)
    assert i18n.detect_system_language({}) == "en"

import logging

from net_info import __version__
from net_info import app as app_module
from net_info.domain.release import PlatformTarget
from net_info.infrastructure.github_release_feed import GitHubReleaseFeed
from net_info.infrastructure.settings_store import SettingsStore


class FakeFeed:
    pass


def test_module_entrypoint_exposes_main():
    import net_info.__main__ as entry

    assert callable(entry.main)
    assert entry.main is app_module.main


def test_default_log_file(monkeypatch, tmp_path):
    settings_path = tmp_path / "net-info" / "settings.json"
    monkeypatch.setattr(app_module, "default_settings_path", lambda: settings_path)
    assert app_module.default_log_file() == settings_path.parent / "app.log"


def test_build_check_for_updates_linux_rpm(monkeypatch):
    feed = FakeFeed()
    monkeypatch.setattr(app_module, "current_target", lambda: PlatformTarget.LINUX)
    monkeypatch.setattr(app_module, "linux_package_kind", lambda: "rpm")
    check = app_module.build_check_for_updates(feed)
    assert check._feed is feed
    assert check._target is PlatformTarget.LINUX
    assert check._package_kind == "rpm"
    assert check._current_version == __version__


def test_build_check_for_updates_non_linux_ignores_package_kind(monkeypatch):
    called = []
    monkeypatch.setattr(app_module, "current_target", lambda: PlatformTarget.WINDOWS)
    monkeypatch.setattr(app_module, "linux_package_kind", lambda: called.append(True) or "deb")
    check = app_module.build_check_for_updates()
    assert isinstance(check._feed, GitHubReleaseFeed)
    assert check._target is PlatformTarget.WINDOWS
    assert check._package_kind is None
    assert called == []


def test_main_composes_application(monkeypatch, tmp_path):
    calls = {}

    class FakeRoot:
        def mainloop(self):
            calls["mainloop"] = True

    class FakeWindow:
        def __init__(self, root, collect, export, check, store):
            calls["window"] = (root, collect, export, check, store)

    monkeypatch.setattr(app_module.tk, "Tk", FakeRoot)
    monkeypatch.setattr(app_module, "MainWindow", FakeWindow)
    monkeypatch.setattr(
        app_module, "setup_logging", lambda level, log_file: calls.setdefault("logging", (level, log_file))
    )
    log_path = tmp_path / "app.log"
    monkeypatch.setattr(app_module, "default_log_file", lambda: log_path)
    settings_path = tmp_path / "settings.json"
    monkeypatch.setattr(app_module, "default_settings_path", lambda: settings_path)
    monkeypatch.setattr(app_module, "build_check_for_updates", lambda: "CHECKER")

    app_module.main()

    assert calls["logging"] == (logging.INFO, str(log_path))
    assert calls["mainloop"] is True
    root, collect, export, check, store = calls["window"]
    assert isinstance(root, FakeRoot)
    assert collect.__class__.__name__ == "CollectNetworkSnapshot"
    assert export.__class__.__name__ == "ExportTxtReport"
    assert check == "CHECKER"
    assert isinstance(store, SettingsStore)
    assert store.path == settings_path

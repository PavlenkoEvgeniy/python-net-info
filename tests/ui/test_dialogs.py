import tkinter as tk
from tkinter import ttk

from net_info import __author__, __email__, __version__
from net_info.config import config
from net_info.domain.release import UpdateInfo
from net_info.ui import dialogs
from net_info.ui.dialogs import AboutDialog, MessageDialog, UpdateDialog
from net_info.ui.i18n import tr


def _texts(widget):
    values = []
    try:
        text = widget.cget("text")
        if text:
            values.append(str(text))
    except tk.TclError:
        pass
    for child in widget.winfo_children():
        values.extend(_texts(child))
    return values


def _tk_labels(widget):
    labels = []
    if isinstance(widget, tk.Label):
        labels.append(widget)
    for child in widget.winfo_children():
        labels.extend(_tk_labels(child))
    return labels


def test_about_dialog_content_and_close(tk_root):
    dialog = AboutDialog(tk_root)
    tk_root.update_idletasks()
    assert dialog.window.title() == tr("about.title", name=config.name)
    assert dialog.window.title() == f"About {config.name}"
    texts = " | ".join(_texts(dialog.window))
    assert "Net Info" in texts
    assert f"Version {__version__}" in texts
    assert "License: MIT" in texts
    assert f"Author: {__author__}" in texts
    assert f"Email: {__email__}" in texts
    assert tr("about.description") in texts
    expected_bg = ttk.Style(tk_root).lookup("TFrame", "background")
    labels = _tk_labels(dialog.window)
    assert len(labels) >= 3
    assert all(str(label.cget("background")) == expected_bg for label in labels)
    dialog.close_button.invoke()
    tk_root.update_idletasks()
    assert not dialog.window.winfo_exists()


def test_about_dialog_without_icon(tk_root, monkeypatch):
    monkeypatch.setattr(dialogs, "load_about_icon", lambda master, size=96: None)
    dialog = AboutDialog(tk_root)
    tk_root.update_idletasks()
    assert dialog.window.winfo_exists()
    dialog.window.destroy()
    tk_root.update_idletasks()


def test_update_dialog_downloads_https(tk_root, monkeypatch):
    opened = []
    monkeypatch.setattr(dialogs, "open_url", lambda url: opened.append(url) or True)
    info = UpdateInfo(
        version="0.2.0",
        download_url="https://example.test/setup.exe",
        release_url="https://github.com/release",
    )
    dialog = UpdateDialog(tk_root, info)
    tk_root.update_idletasks()
    assert dialog.window.title() == tr("dialog.update.title")
    texts = " | ".join(_texts(dialog.window))
    assert "0.2.0" in texts
    assert __version__ in texts
    assert "https://example.test/setup.exe" in texts
    dialog.download_button.invoke()
    assert opened == ["https://example.test/setup.exe"]
    tk_root.update_idletasks()
    assert not dialog.window.winfo_exists()


def test_update_dialog_falls_back_to_release_url_and_logs_failure(tk_root, monkeypatch):
    opened = []
    monkeypatch.setattr(dialogs, "open_url", lambda url: opened.append(url) or False)
    info = UpdateInfo(
        version="0.2.0",
        download_url="http://insecure.test/setup.exe",
        release_url="https://github.com/release",
    )
    dialog = UpdateDialog(tk_root, info)
    tk_root.update_idletasks()
    dialog.download_button.invoke()
    assert opened == ["https://github.com/release"]
    tk_root.update_idletasks()
    assert not dialog.window.winfo_exists()


def test_message_dialog_levels(tk_root):
    for method, level in (
        (MessageDialog.show_error, "error"),
        (MessageDialog.show_warning, "warning"),
        (MessageDialog.show_info, "info"),
    ):
        dialog = method("Title", "Message body", tk_root)
        tk_root.update_idletasks()
        assert dialog.window.title() == "Title"
        assert "Message body" in _texts(dialog.window)
        expected_bg = ttk.Style(tk_root).lookup("TFrame", "background")
        for label in _tk_labels(dialog.window):
            assert str(label.cget("background")) == expected_bg
        dialog.ok_button.invoke()
        tk_root.update_idletasks()
        assert not dialog.window.winfo_exists()

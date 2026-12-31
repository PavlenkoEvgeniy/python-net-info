from net_info.ui import icon


def test_package_icon_exists():
    path = icon.package_icon_path()
    assert path.exists()
    assert path.name == "icon.png"


def test_load_window_icon(tk_root):
    photo = icon.load_window_icon(tk_root)
    assert photo is not None
    assert photo.width() == 256
    assert getattr(tk_root, "_net_info_icon") is photo


def test_about_icon_exists():
    path = icon.about_icon_path()
    assert path.exists()
    assert path.name == "about_icon.png"


def test_load_about_icon_uses_bundled_96_px_asset(tk_root):
    photo = icon.load_about_icon(tk_root)
    assert photo is not None
    assert photo.width() == 96
    smaller = icon.load_about_icon(tk_root, 48)
    assert smaller is not None
    assert smaller.width() == 48
    larger = icon.load_about_icon(tk_root, 512)
    assert larger is not None
    assert larger.width() == 96


def test_icon_load_failures_return_none(tk_root, tmp_path, monkeypatch):
    missing = tmp_path / "missing.png"
    monkeypatch.setattr(icon, "package_icon_path", lambda: missing)
    monkeypatch.setattr(icon, "about_icon_path", lambda: missing)
    assert icon.load_window_icon(tk_root) is None
    assert icon.load_about_icon(tk_root) is None

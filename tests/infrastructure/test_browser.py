from net_info.infrastructure import browser


def test_open_https_url(monkeypatch):
    opened = []
    monkeypatch.setattr(browser.webbrowser, "open", lambda url: opened.append(url) or True)
    assert browser.open_url("https://example.test/download") is True
    assert opened == ["https://example.test/download"]


def test_open_url_rejects_failures_and_non_https(monkeypatch):
    called = []
    monkeypatch.setattr(browser.webbrowser, "open", lambda url: called.append(url) or False)
    assert browser.open_url("https://example.test/download") is False
    assert browser.open_url("http://example.test/download") is False
    assert browser.open_url(None) is False  # type: ignore[arg-type]
    assert called == ["https://example.test/download"]

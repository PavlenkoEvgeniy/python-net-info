import pytest

from net_info.application.check_for_updates import CheckForUpdates
from net_info.domain.release import (
    RELEASES_PAGE,
    PlatformTarget,
    Release,
    ReleaseAsset,
)


class FakeFeed:
    def __init__(self, release=None, error=None):
        self.release = release
        self.error = error
        self.calls = 0

    def latest_release(self):
        self.calls += 1
        if self.error is not None:
            raise self.error
        return self.release


def test_no_release_returns_none():
    feed = FakeFeed(None)
    assert CheckForUpdates(feed, "0.1.0").execute() is None
    assert feed.calls == 1


def test_release_without_numeric_version_returns_none():
    feed = FakeFeed(Release("nightly", RELEASES_PAGE))
    assert CheckForUpdates(feed, "0.1.0").execute() is None


def test_invalid_current_version_returns_none():
    feed = FakeFeed(Release("v0.2.0", RELEASES_PAGE))
    assert CheckForUpdates(feed, "not-a-version").execute() is None


def test_older_or_equal_release_is_not_newer():
    assert CheckForUpdates(FakeFeed(Release("v0.1.0", RELEASES_PAGE)), "0.1.0").execute() is None
    assert CheckForUpdates(FakeFeed(Release("v0.1", RELEASES_PAGE)), "0.1.0").execute() is None
    assert CheckForUpdates(FakeFeed(Release("v0.0.9", RELEASES_PAGE)), "0.1.0").execute() is None


def test_newer_release_selects_platform_asset():
    assets = (
        ReleaseAsset("NetInfo-0.2.0-linux-amd64.rpm", "https://example.test/net.rpm"),
        ReleaseAsset("NetInfo-0.2.0-linux-amd64.deb", "https://example.test/net.deb"),
    )
    feed = FakeFeed(Release("v0.2.0", "https://github.com/release", assets))
    info = CheckForUpdates(
        feed,
        current_version="0.1.0",
        target=PlatformTarget.LINUX,
        package_kind="rpm",
    ).execute()
    assert info is not None
    assert info.version == "0.2.0"
    assert info.download_url == "https://example.test/net.rpm"
    assert info.release_url == "https://github.com/release"


def test_non_https_release_url_falls_back_to_releases_page():
    feed = FakeFeed(Release("v0.2.0", "http://insecure.test/release"))
    info = CheckForUpdates(feed, "0.1.0", PlatformTarget.WINDOWS).execute()
    assert info is not None
    assert info.release_url == RELEASES_PAGE
    assert info.download_url == RELEASES_PAGE


def test_feed_error_propagates():
    feed = FakeFeed(error=OSError("offline"))
    with pytest.raises(OSError):
        CheckForUpdates(feed, "0.1.0").execute()

import json

import pytest

from net_info.domain.release import RELEASES_PAGE, Release, ReleaseAsset
from net_info.infrastructure import github_release_feed as feed_module
from net_info.infrastructure.github_release_feed import (
    LATEST_RELEASE_API,
    GitHubReleaseFeed,
    parse_release_payload,
)


def test_parse_release_payload_rejects_malformed():
    assert parse_release_payload(None) is None
    assert parse_release_payload([]) is None
    assert parse_release_payload({}) is None
    assert parse_release_payload({"tag_name": "  "}) is None
    assert parse_release_payload({"tag_name": 123}) is None


def test_parse_release_payload_defaults_and_filters_assets():
    payload = {
        "tag_name": " v1.2.0 ",
        "html_url": "http://insecure.test/release",
        "assets": [
            {"name": "NetInfo-1.2.0-linux-amd64.deb", "browser_download_url": "https://example.test/a.deb"},
            {"name": "insecure", "browser_download_url": "http://example.test/b"},
            {"name": "no-url"},
            "not-a-dict",
        ],
    }
    release = parse_release_payload(payload)
    assert release == Release(
        tag="v1.2.0",
        release_url=RELEASES_PAGE,
        assets=(ReleaseAsset("NetInfo-1.2.0-linux-amd64.deb", "https://example.test/a.deb"),),
    )


def test_parse_release_payload_keeps_https_release_url_and_missing_assets():
    payload = {"tag_name": "v1.2.0", "html_url": "https://github.com/release"}
    release = parse_release_payload(payload)
    assert release is not None
    assert release.release_url == "https://github.com/release"
    assert release.assets == ()

    payload["assets"] = "not-a-list"
    assert parse_release_payload(payload).assets == ()


class FakeResponse:
    def __init__(self, body):
        self.body = body
        self.read_amount = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def read(self, amount):
        self.read_amount = amount
        return self.body


def test_fetch_payload_builds_request_and_returns_dict():
    captured = {}
    response = FakeResponse(b'{"tag_name": "v1.0.0"}')

    def fake_opener(request, timeout):
        captured["request"] = request
        captured["timeout"] = timeout
        return response

    feed = GitHubReleaseFeed(
        timeout=3.5,
        max_response_bytes=100,
        version="9.9.9",
        opener=fake_opener,
    )
    payload = feed.fetch_payload()
    assert payload == {"tag_name": "v1.0.0"}
    request = captured["request"]
    assert request.full_url == LATEST_RELEASE_API
    assert request.get_header("User-agent") == "NetInfo/9.9.9"
    assert request.get_header("Accept") == "application/vnd.github+json"
    assert captured["timeout"] == 3.5
    assert response.read_amount == 100


def test_fetch_payload_rejects_non_object():
    feed = GitHubReleaseFeed(opener=lambda request, timeout: FakeResponse(b"[]"))
    with pytest.raises(ValueError):
        feed.fetch_payload()


def test_latest_release_parses_payload():
    payload = {"tag_name": "v0.2.0", "html_url": "https://github.com/release"}
    feed = GitHubReleaseFeed(
        opener=lambda request, timeout: FakeResponse(json.dumps(payload).encode("utf-8"))
    )
    release = feed.latest_release()
    assert release is not None
    assert release.tag == "v0.2.0"


def test_constants():
    assert feed_module.REPOSITORY == "PavlenkoEvgeniy/python-net-info"
    assert LATEST_RELEASE_API.startswith("https://api.github.com/")

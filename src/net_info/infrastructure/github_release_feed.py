"""Fetch public GitHub release metadata for update checks."""

from __future__ import annotations

import json
import urllib.request
from typing import Any, Callable, Optional

from .. import __version__
from ..config import config
from ..domain.release import RELEASES_PAGE, Release, ReleaseAsset
from ..application.ports import ReleaseFeed

REPOSITORY = "PavlenkoEvgeniy/python-net-info"
LATEST_RELEASE_API = f"https://api.github.com/repos/{REPOSITORY}/releases/latest"


def parse_release_payload(payload: Any) -> Optional[Release]:
    """Turn a GitHub ``releases/latest`` payload into a Release.

    Returns None when the payload is malformed or has no tag name.
    """
    if not isinstance(payload, dict):
        return None
    tag = payload.get("tag_name")
    if not isinstance(tag, str) or not tag.strip():
        return None
    release_url = payload.get("html_url")
    if not isinstance(release_url, str) or not release_url.startswith("https://"):
        release_url = RELEASES_PAGE
    assets = []
    raw_assets = payload.get("assets")
    if isinstance(raw_assets, list):
        for item in raw_assets:
            if not isinstance(item, dict):
                continue
            name = item.get("name")
            url = item.get("browser_download_url")
            if (
                isinstance(name, str)
                and isinstance(url, str)
                and url.startswith("https://")
            ):
                assets.append(ReleaseAsset(name=name, url=url))
    return Release(tag=tag.strip(), release_url=release_url, assets=tuple(assets))


class GitHubReleaseFeed(ReleaseFeed):
    """Release feed backed by the GitHub Releases API."""

    def __init__(
        self,
        timeout: float = config.request_timeout_seconds,
        max_response_bytes: int = config.max_response_bytes,
        version: str = __version__,
        opener: Callable[..., Any] = urllib.request.urlopen,
    ) -> None:
        self._timeout = timeout
        self._max_response_bytes = max_response_bytes
        self._version = version
        self._opener = opener

    def fetch_payload(self) -> Any:
        """Fetch and decode the latest release payload."""
        request = urllib.request.Request(
            LATEST_RELEASE_API,
            headers={
                "Accept": "application/vnd.github+json",
                "User-Agent": f"NetInfo/{self._version}",
            },
        )
        with self._opener(request, timeout=self._timeout) as response:
            body = response.read(self._max_response_bytes)
        payload = json.loads(body.decode("utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("the release payload is not an object")
        return payload

    def latest_release(self) -> Optional[Release]:
        """Fetch and parse the latest release."""
        return parse_release_payload(self.fetch_payload())

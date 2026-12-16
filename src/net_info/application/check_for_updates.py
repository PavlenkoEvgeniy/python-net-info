"""Use case: compare the latest release with the running version."""

from __future__ import annotations

from typing import Optional

from .. import __version__
from ..domain.release import (
    RELEASES_PAGE,
    PlatformTarget,
    UpdateInfo,
    Version,
    select_download_url,
)
from .ports import ReleaseFeed


class CheckForUpdates:
    """Ask the release feed for a newer version than the running one."""

    def __init__(
        self,
        feed: ReleaseFeed,
        current_version: str = __version__,
        target: PlatformTarget = PlatformTarget.LINUX,
        package_kind: Optional[str] = None,
    ) -> None:
        self._feed = feed
        self._current_version = current_version
        self._target = target
        self._package_kind = package_kind

    def execute(self) -> Optional[UpdateInfo]:
        """Return update information when the release is strictly newer."""
        release = self._feed.latest_release()
        if release is None:
            return None
        version = release.version
        current = Version.parse(self._current_version)
        if version is None or current is None or not version.is_newer_than(current):
            return None
        release_url = (
            release.release_url
            if release.release_url.startswith("https://")
            else RELEASES_PAGE
        )
        return UpdateInfo(
            version=str(version),
            download_url=select_download_url(
                release.assets,
                self._target,
                package_kind=self._package_kind,
                release_url=release_url,
            ),
            release_url=release_url,
        )

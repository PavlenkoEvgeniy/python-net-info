"""Version and release domain concepts."""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum
from typing import Optional, Tuple

RELEASES_PAGE = "https://github.com/PavlenkoEvgeniy/python-net-info/releases/latest"

_VERSION_PATTERN = re.compile(r"(\d+(?:\.\d+)*)")


@dataclass(frozen=True)
class Version:
    """A dotted numeric version compared without trailing-zero noise."""

    parts: Tuple[int, ...]

    @classmethod
    def parse(cls, text: str) -> Optional["Version"]:
        """Extract the first dotted numeric version from a tag or string."""
        match = _VERSION_PATTERN.search(text or "")
        if match is None:
            return None
        return cls(tuple(int(part) for part in match.group(1).split(".")))

    def _padded(self, length: int) -> Tuple[int, ...]:
        return self.parts + (0,) * (length - len(self.parts))

    def is_newer_than(self, other: "Version") -> bool:
        """Return True when this version is strictly newer than ``other``."""
        length = max(len(self.parts), len(other.parts))
        return self._padded(length) > other._padded(length)

    def __str__(self) -> str:
        return ".".join(str(part) for part in self.parts)


class PlatformTarget(str, Enum):
    """Operating-system family a release asset targets."""

    WINDOWS = "windows"
    MACOS = "macos"
    LINUX = "linux"

    @classmethod
    def from_sys_platform(cls, value: str) -> "PlatformTarget":
        """Map a ``sys.platform`` value to a target."""
        if value.startswith("win"):
            return cls.WINDOWS
        if value == "darwin":
            return cls.MACOS
        return cls.LINUX


@dataclass(frozen=True)
class ReleaseAsset:
    """A downloadable file attached to a release."""

    name: str
    url: str


@dataclass(frozen=True)
class Release:
    """Release metadata fetched from GitHub."""

    tag: str
    release_url: str
    assets: Tuple[ReleaseAsset, ...] = ()

    @property
    def version(self) -> Optional[Version]:
        """Parsed numeric version, or None when the tag has no number."""
        return Version.parse(self.tag)


@dataclass(frozen=True)
class UpdateInfo:
    """A newer release and the download link for the current platform."""

    version: str
    download_url: str
    release_url: str


def _https_target_assets(
    assets: Tuple[ReleaseAsset, ...], target: PlatformTarget
) -> list:
    key = target.value
    return [
        asset
        for asset in assets
        if key in asset.name.lower() and asset.url.startswith("https://")
    ]


def select_download_url(
    assets: Tuple[ReleaseAsset, ...],
    target: PlatformTarget,
    package_kind: Optional[str] = None,
    release_url: str = RELEASES_PAGE,
) -> str:
    """Pick the direct installer URL for the platform.

    Linux prefers the distribution's package type, Windows setup/MSI, macOS
    disk image/pkg; the release page is the fallback.
    """
    matches = _https_target_assets(assets, target)
    if not matches:
        return release_url

    if target is PlatformTarget.LINUX:
        kinds = []
        if package_kind:
            kinds.append(f".{package_kind}")
        kinds.extend((".deb", ".rpm", ".appimage"))
        for suffix in dict.fromkeys(kinds):
            for asset in matches:
                if asset.name.lower().endswith(suffix):
                    return asset.url
    elif target is PlatformTarget.WINDOWS:
        for asset in matches:
            name = asset.name.lower()
            if "setup" in name or name.endswith(".msi"):
                return asset.url
    else:
        for suffix in (".dmg", ".pkg"):
            for asset in matches:
                if asset.name.lower().endswith(suffix):
                    return asset.url

    return matches[0].url

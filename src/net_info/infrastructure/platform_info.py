"""Detect the current platform target and Linux package family."""

from __future__ import annotations

import shutil
import sys
from typing import Callable, Optional

from ..domain.release import PlatformTarget

_DEB_DISTROS = {
    "debian",
    "ubuntu",
    "linuxmint",
    "pop",
    "elementary",
    "zorin",
}
_RPM_DISTROS = {
    "fedora",
    "rhel",
    "centos",
    "rocky",
    "almalinux",
    "opensuse",
    "opensuse-leap",
    "opensuse-tumbleweed",
    "suse",
    "amzn",
}


def current_target(platform: Optional[str] = None) -> PlatformTarget:
    """Map the running ``sys.platform`` to a release target."""
    return PlatformTarget.from_sys_platform(sys.platform if platform is None else platform)


def linux_package_kind(
    os_release: str = "/etc/os-release",
    which: Callable[[str], Optional[str]] = shutil.which,
) -> str:
    """Return ``deb`` or ``rpm`` for the running Linux distribution."""
    identifiers = set()
    try:
        with open(os_release, encoding="utf-8") as handle:
            for line in handle:
                key, _, value = line.partition("=")
                if key in ("ID", "ID_LIKE"):
                    identifiers.update(
                        value.strip().strip('"').lower().split()
                    )
    except OSError:
        pass

    if identifiers & _DEB_DISTROS:
        return "deb"
    if identifiers & _RPM_DISTROS:
        return "rpm"
    if which("apt-get") or which("dpkg"):
        return "deb"
    if which("dnf") or which("yum") or which("zypper") or which("rpm"):
        return "rpm"
    return "deb"

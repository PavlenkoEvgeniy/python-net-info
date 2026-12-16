from net_info.domain.release import PlatformTarget
from net_info.infrastructure.platform_info import current_target, linux_package_kind


def test_current_target_explicit_and_default():
    assert current_target("win32") is PlatformTarget.WINDOWS
    assert current_target("darwin") is PlatformTarget.MACOS
    assert current_target("linux") is PlatformTarget.LINUX
    assert current_target() in (
        PlatformTarget.LINUX,
        PlatformTarget.WINDOWS,
        PlatformTarget.MACOS,
    )


def test_linux_package_kind_reads_os_release(tmp_path):
    deb = tmp_path / "deb"
    deb.write_text('NAME="Ubuntu"\nID=ubuntu\nID_LIKE=debian\n', encoding="utf-8")
    assert linux_package_kind(str(deb), which=lambda name: None) == "deb"

    rpm = tmp_path / "rpm"
    rpm.write_text('ID="fedora"\nID_LIKE="rhel centos"\n', encoding="utf-8")
    assert linux_package_kind(str(rpm), which=lambda name: None) == "rpm"

    other = tmp_path / "other"
    other.write_text("NAME=Arch\n", encoding="utf-8")
    assert (
        linux_package_kind(
            str(other), which=lambda name: "/usr/bin/rpm" if name == "rpm" else None
        )
        == "rpm"
    )


def test_linux_package_kind_falls_back_to_tools_on_missing_file(tmp_path):
    missing = str(tmp_path / "missing")
    assert linux_package_kind(missing, which=lambda name: "/usr/bin/apt-get" if name == "apt-get" else None) == "deb"
    assert linux_package_kind(missing, which=lambda name: "/usr/bin/dpkg" if name == "dpkg" else None) == "deb"
    assert linux_package_kind(missing, which=lambda name: "/usr/bin/dnf" if name == "dnf" else None) == "rpm"
    assert linux_package_kind(missing, which=lambda name: "/usr/bin/yum" if name == "yum" else None) == "rpm"
    assert linux_package_kind(missing, which=lambda name: "/usr/bin/zypper" if name == "zypper" else None) == "rpm"
    assert linux_package_kind(missing, which=lambda name: None) == "deb"

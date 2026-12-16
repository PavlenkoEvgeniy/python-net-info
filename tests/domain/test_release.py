from net_info.domain.release import (
    RELEASES_PAGE,
    PlatformTarget,
    Release,
    ReleaseAsset,
    UpdateInfo,
    Version,
    select_download_url,
)


def test_version_parse_extracts_first_numeric_run():
    assert Version.parse("v1.2.3").parts == (1, 2, 3)
    assert Version.parse("release-2.0") == Version((2, 0))
    assert Version.parse("") is None
    assert Version.parse("no digits") is None
    assert Version.parse(None) is None  # type: ignore[arg-type]


def test_version_comparison_pads_trailing_zeros():
    assert Version.parse("0.2.0").is_newer_than(Version.parse("0.1.0"))
    assert not Version.parse("0.1.0").is_newer_than(Version.parse("0.1"))
    assert not Version.parse("0.1").is_newer_than(Version.parse("0.1.0"))
    assert not Version.parse("0.0.9").is_newer_than(Version.parse("0.1.0"))
    assert Version.parse("1.0").is_newer_than(Version.parse("0.9.9.9"))


def test_version_str():
    assert str(Version((1, 2, 3))) == "1.2.3"


def test_platform_target_mapping():
    assert PlatformTarget.from_sys_platform("win32") is PlatformTarget.WINDOWS
    assert PlatformTarget.from_sys_platform("darwin") is PlatformTarget.MACOS
    assert PlatformTarget.from_sys_platform("linux") is PlatformTarget.LINUX
    assert PlatformTarget.from_sys_platform("freebsd") is PlatformTarget.LINUX


def test_release_version_property():
    assert str(Release("v1.2.0", RELEASES_PAGE).version) == "1.2.0"
    assert Release("nightly", RELEASES_PAGE).version is None


def test_select_download_url_without_matching_asset_falls_back_to_release_page():
    assets = (
        ReleaseAsset("NetInfo-0.2.0-macos.dmg", "https://example.test/macos.dmg"),
        ReleaseAsset("NetInfo-0.2.0-linux-amd64.deb", "http://insecure.test/linux.deb"),
    )
    assert (
        select_download_url(assets, PlatformTarget.WINDOWS, release_url="https://rel.test")
        == "https://rel.test"
    )
    assert select_download_url((), PlatformTarget.LINUX) == RELEASES_PAGE


def test_select_download_url_linux_package_preference():
    assets = (
        ReleaseAsset("NetInfo-0.2.0-linux-amd64.rpm", "https://example.test/linux.rpm"),
        ReleaseAsset("NetInfo-0.2.0-linux-amd64.deb", "https://example.test/linux.deb"),
        ReleaseAsset("NetInfo-0.2.0-linux-x86_64.AppImage", "https://example.test/linux.appimage"),
    )
    assert (
        select_download_url(assets, PlatformTarget.LINUX, package_kind="rpm")
        == "https://example.test/linux.rpm"
    )
    assert (
        select_download_url(assets, PlatformTarget.LINUX, package_kind="deb")
        == "https://example.test/linux.deb"
    )
    assert (
        select_download_url(assets, PlatformTarget.LINUX, package_kind="apk")
        == "https://example.test/linux.deb"
    )


def test_select_download_url_linux_only_appimage_or_unknown_suffix():
    appimage = (
        ReleaseAsset("NetInfo-0.2.0-linux-x86_64.appimage", "https://example.test/appimage"),
    )
    assert (
        select_download_url(appimage, PlatformTarget.LINUX)
        == "https://example.test/appimage"
    )
    unknown = (
        ReleaseAsset("NetInfo-0.2.0-linux.tar.gz", "https://example.test/linux.tar.gz"),
    )
    assert select_download_url(unknown, PlatformTarget.LINUX) == "https://example.test/linux.tar.gz"


def test_select_download_url_windows_prefers_setup_then_msi():
    setup_assets = (
        ReleaseAsset("NetInfo-0.2.0-windows-portable.exe", "https://example.test/portable.exe"),
        ReleaseAsset("NetInfo-0.2.0-windows-setup.exe", "https://example.test/setup.exe"),
    )
    assert (
        select_download_url(setup_assets, PlatformTarget.WINDOWS)
        == "https://example.test/setup.exe"
    )
    msi_assets = (
        ReleaseAsset("NetInfo-0.2.0-windows-portable.exe", "https://example.test/portable.exe"),
        ReleaseAsset("NetInfo-0.2.0-windows.msi", "https://example.test/net.msi"),
    )
    assert (
        select_download_url(msi_assets, PlatformTarget.WINDOWS)
        == "https://example.test/net.msi"
    )
    fallback = (
        ReleaseAsset("NetInfo-0.2.0-windows-portable.exe", "https://example.test/portable.exe"),
    )
    assert (
        select_download_url(fallback, PlatformTarget.WINDOWS)
        == "https://example.test/portable.exe"
    )


def test_select_download_url_macos_prefers_dmg_then_pkg():
    assets = (
        ReleaseAsset("NetInfo-0.2.0-macos.zip", "https://example.test/zip"),
        ReleaseAsset("NetInfo-0.2.0-macos.pkg", "https://example.test/pkg"),
        ReleaseAsset("NetInfo-0.2.0-macos.dmg", "https://example.test/dmg"),
    )
    assert select_download_url(assets, PlatformTarget.MACOS) == "https://example.test/dmg"
    assert (
        select_download_url((assets[0], assets[1]), PlatformTarget.MACOS)
        == "https://example.test/pkg"
    )
    assert select_download_url(assets[:1], PlatformTarget.MACOS) == "https://example.test/zip"


def test_update_info_fields():
    info = UpdateInfo("0.2.0", "https://example.test/setup.exe", "https://example.test/release")
    assert info.version == "0.2.0"

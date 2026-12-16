#!/usr/bin/env bash
# Build the Debian and RPM installers from a PyInstaller one-file binary.
#
# Usage: build_packages.sh <version> <pyinstaller-binary> <output-dir>
set -euo pipefail

if [ "$#" -ne 3 ]; then
  echo "usage: $0 <version> <pyinstaller-binary> <output-dir>" >&2
  exit 2
fi

version=$1
binary=$2
outdir=$3
repo_root=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
workdir=$(mktemp -d)
trap 'rm -rf "$workdir"' EXIT

mkdir -p "$outdir"
architecture=$(dpkg --print-architecture)

# --- Debian package ---------------------------------------------------------
debroot="$workdir/deb"
install -Dm755 "$binary" "$debroot/usr/bin/net-info"
install -Dm644 "$repo_root/packaging/linux/net-info.desktop" \
  "$debroot/usr/share/applications/net-info.desktop"
install -Dm644 "$repo_root/packaging/linux/net-info.png" \
  "$debroot/usr/share/icons/hicolor/256x256/apps/net-info.png"

mkdir -p "$debroot/DEBIAN"
installed_size=$(du -sk "$debroot" | cut -f1)
cat > "$debroot/DEBIAN/control" <<EOF
Package: net-info
Version: $version
Section: net
Priority: optional
Architecture: $architecture
Maintainer: Pavlenko Evgeniy <pavlenkoevgeniy85@gmail.com>
Installed-Size: $installed_size
Depends: libc6
Description: Show network interfaces, routes, DNS, and connections
 Net Info shows network interfaces, addresses, routes, DNS configuration,
 connections, listening sockets, neighbours, current Wi-Fi link, and traffic
 counters in a desktop window and saves a plain-text report.
EOF
chmod 0644 "$debroot/DEBIAN/control"
dpkg-deb --build --root-owner-group "$debroot" \
  "$outdir/NetInfo-$version-linux-$architecture.deb"

# --- RPM package ------------------------------------------------------------
topdir="$workdir/rpm"
mkdir -p "$topdir/BUILD" "$topdir/RPMS" "$topdir/SOURCES" \
  "$topdir/SPECS" "$topdir/SRPMS"
cp "$binary" "$topdir/SOURCES/NetInfo"
cp "$repo_root/packaging/linux/net-info.desktop" "$topdir/SOURCES/"
cp "$repo_root/packaging/linux/net-info.png" "$topdir/SOURCES/"
sed "s/@VERSION@/$version/g" "$repo_root/packaging/linux/net-info.spec" \
  > "$topdir/SPECS/net-info.spec"
rpmbuild --define "_topdir $topdir" -bb "$topdir/SPECS/net-info.spec"

rpm_path=$(find "$topdir/RPMS" -name '*.rpm' -print -quit)
cp "$rpm_path" "$outdir/NetInfo-$version-linux-$(uname -m).rpm"

echo "Packages written to $outdir:"
ls -1 "$outdir"

Name:           net-info
Version:        @VERSION@
Release:        1
Summary:        Show network interfaces, routes, DNS, and connections
License:        MIT
URL:            https://github.com/PavlenkoEvgeniy/python-net-info
BuildArch:      %{_arch}

# The PyInstaller one-file payload follows the ELF image; stripping it could
# damage the archive, so skip the post-install strip and byte-compile steps.
%global __os_install_post %{nil}

%description
Net Info shows network interfaces, addresses, routes, DNS configuration,
connections, listening sockets, neighbours, current Wi-Fi link, and traffic
counters in a desktop window and saves a plain-text report.
The application is a self-contained PyInstaller build.

%install
install -Dm755 %{_sourcedir}/NetInfo %{buildroot}%{_bindir}/net-info
install -Dm644 %{_sourcedir}/net-info.desktop %{buildroot}%{_datadir}/applications/net-info.desktop
install -Dm644 %{_sourcedir}/net-info.png %{buildroot}%{_datadir}/icons/hicolor/256x256/apps/net-info.png

%files
%{_bindir}/net-info
%{_datadir}/applications/net-info.desktop
%{_datadir}/icons/hicolor/256x256/apps/net-info.png

<p align="center">
  <img src="assets/icon.png" alt="Net Info icon" width="128">
</p>

# 🌐 Net Info

A read-only desktop utility that shows the network state of your computer in one
window and saves a complete plain-text report. Built with Python and Tkinter.

## ✨ Features

- 🌐 **Interfaces** — name, MAC, MTU, up/running state, speed, duplex, flags, IPv4 and
  IPv6 addresses with prefix lengths, masks, and broadcast addresses
- 🔌 **Connections** — protocol, local and remote endpoints, state, PID, and process name
- 👂 **Listening sockets** — TCP/UDP sockets waiting for traffic
- 🧭 **Routes** — destination, gateway, interface, metric, flags, and address family
- 🧾 **DNS** — configured servers and search domains
- 🏘️ **Neighbors** — ARP/neighbour table entries
- 📶 **Wi-Fi** — the current Wi-Fi link (SSID, signal, BSSID) when the OS exposes it
- 📊 **Traffic** — per-interface bytes, packets, errors, and drops
- ↕️ **Sortable tables** — click any column heading to sort, click again to reverse
- 🔄 **Background refresh** — startup snapshot plus Refresh / F5 without freezing the UI
- 💾 **TXT report** — save the complete snapshot as one UTF-8 text file
- 🌍 **Interface languages** — English and Russian, chosen from the OS locale on first
  launch and switchable under File → Language (applies after restart)
- ℹ️ **About dialog** and **update check** matching the sibling
  `python-image-manipulator` project
- 📦 **Installers** for Linux (`.deb`, `.rpm`), Windows (`setup.exe`), and macOS (`.dmg`)

Collection is read-only: Net Info never changes network configuration and never asks
for administrator privileges. If a section needs privileges or an OS tool is missing,
that section is empty and a note appears in the Summary tab and in the report. On
Windows, routes, DNS, and neighbors use PowerShell when available and automatically
fall back to `netstat`, `ipconfig`, and `arp` when PowerShell is blocked by a policy.

## 🖼️ Screenshot

<p align="center">
  <img src="assets/screenshot.png" alt="Net Info main window on the Connections tab" width="1000">
</p>

## 📦 Download

Installers are published with every release:

| Platform | Installer | Install |
|----------|-----------|---------|
| Debian / Ubuntu | `NetInfo-<version>-linux-amd64.deb` | `sudo apt install ./<file>.deb` |
| Fedora / RHEL / openSUSE | `NetInfo-<version>-linux-<arch>.rpm` | `sudo dnf install ./<file>.rpm` or `sudo zypper install ./<file>.rpm` |
| Windows 10/11 | `NetInfo-<version>-windows-setup.exe` | Run the wizard |
| macOS | `NetInfo-<version>-macos.dmg` | Open and drag to Applications |

| Platform | Uninstall |
|----------|-----------|
| Debian / Ubuntu | `sudo apt remove net-info` |
| Fedora / RHEL / openSUSE | `sudo dnf remove net-info` or `sudo zypper remove net-info` |
| Windows | Settings → Apps → Net Info → Uninstall |
| macOS | Move Net Info from Applications to the Trash |

The installers are **unsigned**. Windows SmartScreen and macOS Gatekeeper may warn;
on macOS, right-click the app and choose **Open** the first time. The application
itself runs without administrator rights after installation.

## 📥 Installation from Source

```bash
git clone https://github.com/PavlenkoEvgeniy/python-net-info.git
cd python-net-info
python -m venv .venv
source .venv/bin/activate  # Linux/macOS
# .venv\Scripts\activate   # Windows
pip install -e ".[dev]"
```

Runtime dependency: `psutil>=5.9` plus the standard library and Tkinter. `Pillow` is a
development-only dependency used to generate the icon.

## 🚀 Running

```bash
python main.py
```

Or, after installation:

```bash
python -m net_info
net-info
```

### How to Use

1. The window opens and collects a snapshot in the background.
2. Browse the tabs: **Summary**, **Interfaces**, **Connections**, **Listening**,
   **Routes**, **DNS**, **Neighbors**, **Wi-Fi**, and **Traffic**.
3. Click a column heading to sort; click again to reverse the order.
4. Press **Refresh** (or F5) to collect a fresh snapshot.
5. Choose **File → Save as TXT…** (or Ctrl+S) to save the complete report. The default
   filename is `net-info-<hostname>-<YYYYMMDD-HHMMSS>.txt`.

## 📝 TXT Report

The report starts with the application version, capture time, host name, and OS, then
contains every section in fixed order: Interfaces, Connections, Listening, Routes,
DNS, Neighbors, Wi-Fi, Traffic, and Notes. Empty sections say `(none)`. Files are
written as UTF-8 with LF line endings.

## 🔄 Update Check

When enabled (the default), the application asks the GitHub Releases API at every
startup whether a newer version exists. Only public release metadata is read — no
personal data or usage information is sent. If a newer version is found, a dialog shows
the direct download for the running OS (Linux `.deb`/`.rpm` chosen by distribution,
Windows `setup.exe`/`.msi`, macOS `.dmg`/`.pkg`), falling back to the release page when
no matching asset exists.

Turn the automatic check off under **Help → Check for Updates Automatically**.
**Help → Check for Updates…** runs a check on demand even when automatic checking is
off. Automatic failures are silent; manual failures and "no updates" results are shown.

## ⚙️ Settings

Preferences are stored in `settings.json` under the platform config directory:

- Linux: `~/.config/net-info/settings.json`
- Windows: `%APPDATA%\net-info\settings.json`
- macOS: `~/Library/Application Support/net-info/settings.json`

The file holds `language` (`en`, `ru`, or `null` to follow the OS locale) and
`check_updates` (boolean). A corrupt file is ignored, invalid fields fall back to their
defaults, and writes are atomic.

## 🏗️ Architecture

The package follows a layered DDD structure in `src/net_info`:

```
ui  ──────────────┐
infrastructure ───┼──► application ──► domain
```

- `domain/` — immutable models of network state (`NetworkInterface`, `IpAddress`,
  `Route`, `DnsConfig`, `Connection`, `ListeningSocket`, `Neighbor`, `WifiLink`,
  `TrafficCounters`, `NetworkSnapshot`, `CollectionResult`) and release policies
  (`Version`, `Release`, `select_download_url`). No I/O, psutil, or Tkinter.
- `application/` — use cases and ports: `CollectNetworkSnapshot`, `render_txt_report`,
  `ExportTxtReport`, `CheckForUpdates`.
- `infrastructure/` — psutil/OS command/file collectors and parsers,
  `GitHubReleaseFeed`, `SettingsStore`, `FileReportWriter`, browser opener,
  platform detection.
- `ui/` — Tkinter window, sortable tables, modal dialogs, i18n catalogs, icon loading,
  and the composition root (`net_info/app.py`).

See `GLOSSARY.md`, `docs/adr/`, and `openspec/` for domain vocabulary, decisions, and
specifications. `openspec/changes/archive/2026-12-16-add-network-inventory-app/` is the
change that created the application.

## 🧪 Development

```bash
make test          # pytest with 100% branch-coverage gate
make run           # run from source
make icon          # regenerate assets/icon.{png,ico,icns} and bundled icon
make pyinstaller   # one-file local build
```

Tests create a real Tk root and skip only if Tk cannot start; on headless Linux run
them under `xvfb-run -a make test`.

CI (`.github/workflows/build.yml`) runs the test suite on Ubuntu, Windows, and macOS
with Python 3.14, builds a one-file PyInstaller binary on each runner, and produces the
platform installers. Pushing a tag matching `v*` creates a GitHub Release and attaches
only those installers.

The version lives in `src/net_info/__init__.py`, `net_info.config.AppConfig.version`,
and `pyproject.toml`; `tests/test_version.py` fails if they disagree.

## ℹ️ About

- **Version:** 0.2.1
- **License:** MIT
- **Author:** Pavlenko Evgeniy
- **Email:** [pavlenkoevgeniy85@gmail.com](mailto:pavlenkoevgeniy85@gmail.com)

Copyright © 2026

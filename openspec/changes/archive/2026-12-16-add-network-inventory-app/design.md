# Design

## Context

`python-net-info` starts as an empty repository. The product is a local read-only desktop
tool: it inspects the running machine's network state, shows it in Tkinter, and writes a
text report. It is not a server, has no database, and has no user accounts. The only
persisted state is two preferences (`language`, `check_updates`). The sibling project
`python-image-manipulator` establishes the house style for the About dialog, update
checks, icon generation, CI, and installers; this design adapts that pipeline to a new
product name and a network domain.

Constraints:

- Python 3.9+; Tkinter for the UI; exactly one third-party runtime dependency (`psutil`).
- Collection logic must be testable without a display and without touching the real OS.
- One-file PyInstaller builds on Ubuntu, Windows, and macOS; installers are unsigned.
- Release assets are the four installer families; raw binaries are not published.
- The repository's working language for code, OpenSpec, glossary, ADRs, and README is
  English; the UI supports English and Russian.

## Goals / Non-Goals

**Goals:**

- A domain model that names network concepts precisely and is independent of psutil,
  Tkinter, and the filesystem.
- Application use cases for collecting a snapshot, rendering/exporting a report, and
  checking for updates, with ports implemented by infrastructure adapters.
- Graceful partial snapshots: one failing section becomes a collection note instead of
  crashing the whole refresh.
- A responsive Tkinter window with sortable tables, background collection, a background
  update check, an About dialog, and TXT export.
- Installers and update selection matching the sibling project's proven pipeline.

**Non-Goals:**

- Packet capture, active scanning, speed/latency tests, public-IP lookup, Wi-Fi scanning,
  saved Wi-Fi profiles, or firewall rules.
- Editing network configuration or requiring elevation. Limited visibility without
  privileges is reported as a note.
- A dependency-injection framework, event sourcing, repositories, or a database.
- Code signing/notarization, auto-install of updates, or 16 interface languages.

## Goals / Decisions

### 1. Four layers with inward dependencies

```
ui  ──────────────┐
infrastructure ───┼──► application ──► domain
```

- `domain/` holds frozen value objects (`NetworkInterface`, `IpAddress`, `Route`,
  `DnsConfig`, `Connection`, `ListeningSocket`, `Neighbor`, `WifiLink`,
  `TrafficCounters`, `SocketEndpoint`, `ProcessRef`), the `NetworkSnapshot` aggregate,
  `CollectionResult`, and update-release concepts (`Version`, `ReleaseAsset`, `Release`,
  `PlatformTarget`, `UpdateInfo`, `select_download_url`). It imports only the standard
  library (`datetime`, `enum`, `re`, `dataclasses`).
- `application/` holds ports (`NetworkCollector`, `ReportWriter`, `ReleaseFeed`) and use
  cases (`CollectNetworkSnapshot`, `render_txt_report`, `ExportTxtReport`,
  `CheckForUpdates`). It imports `domain/`.
- `infrastructure/` implements ports: psutil/OS collectors and parsers, file report
  writer, GitHub release feed, platform detection, settings store, browser opener.
- `ui/` is the Tkinter adapter and composition root (`net_info/app.py`). Widgets never perform
  network I/O or OS calls directly; they call use cases.

### 2. Snapshot is the aggregate, collection notes preserve partial success

A `NetworkSnapshot` is an immutable point-in-time picture: host info, interfaces,
routes, DNS config, active connections, listening sockets, neighbours, Wi-Fi links, and
traffic counters. Each section is collected independently; a failure (for example
`psutil.AccessDenied` on socket PIDs) produces a `CollectionNote(section, message)` and
an empty section rather than aborting the collection. `CollectionResult` pairs the
snapshot with the notes so both the UI Summary tab and the TXT report can show them.

### 3. Cross-platform collection: psutil plus small OS adapters

`psutil` supplies interfaces/addresses/stats, connections, traffic counters, and process
names. Missing sections are parsed by small, pure functions fed by files or commands:

- Routes: `/proc/net/route` and `/proc/net/ipv6_route` (Linux), `netstat -rn` (macOS),
  PowerShell `Get-NetRoute` JSON (Windows).
- DNS: `/etc/resolv.conf` (Linux), `scutil --dns` (macOS), PowerShell
  `Get-DnsClientServerAddress` + `Get-DnsClientGlobalSetting` JSON (Windows).
- Neighbours: `/proc/net/arp` (Linux), `arp -an` (macOS), PowerShell `Get-NetNeighbor`
  JSON (Windows).
- Current Wi-Fi link: `iw dev`/`iw dev <if> link`, falling back to `nmcli` (Linux);
  `networksetup` hardware-port lookup (macOS); `netsh wlan show interfaces` (Windows).
  Best effort only; absence is not an error.

Parsers accept text and return domain objects, so tests use fixtures and no real OS
commands. Command execution is isolated in `SubprocessRunner` with a timeout and
encoding fallback.

### 4. Tk-free core and background workers in the UI

Collection and update checks run in daemon threads that put results on a
`queue.Queue`; a `root.after` poll on the main thread drains it and updates widgets.
Workers never touch Tk. This keeps the UI responsive and makes the use cases callable
without Tk.

### 5. TXT report is a pure rendering over the snapshot

`render_txt_report(snapshot, notes, app_version)` returns the complete report as a
string: header with version/host/OS/time, then fixed-order sections (Interfaces,
Connections, Listening, Routes, DNS, Neighbors, Wi-Fi, Traffic, Notes) with aligned
tables and `(none)` for empty sections. `ExportTxtReport` composes rendering with a
`ReportWriter` port; `FileReportWriter` writes UTF-8 with `\n` newlines. The suggested
filename is `net-info-<sanitized-host>-<YYYYMMDD-HHMMSS>.txt`.

### 6. Update policy reuses the sibling's model split by layer

Domain `Version.parse` extracts the first dotted numeric run and compares with trailing
zeros padded; only strictly newer versions count. `select_download_url` prefers `.deb` /
`.rpm` by Linux distribution, `setup`/`.msi` on Windows, `.dmg`/`.pkg` on macOS, then the
release page. `GitHubReleaseFeed` is the only network code (`urllib`, HTTPS, 6 s timeout,
1 MB cap, generic user agent); `CheckForUpdates` compares the fetched release with the
running version. The UI checks automatically after a short startup delay when enabled and
always allows a manual check; automatic failures are silent, manual failures are shown.

### 7. Settings are two validated fields in an atomic JSON file

`SettingsStore` stores `{"version": 1, "language": "en"|"ru"|null, "check_updates": bool}`
under the platform config directory (`~/.config/net-info/`, `%APPDATA%\net-info\`, or
`~/Library/Application Support/net-info/`). Missing or corrupt files fall back to
defaults; invalid fields fall back individually; writes use a temp file + `os.replace`.
`language: null` means "follow the OS locale" on startup.

### 8. Icon generated by a reproducible script

`tools/generate_icon.py` draws a supersampled rounded gradient tile (indigo → teal) with
a white network graph (nodes and links) and a magnifier badge, then writes
`assets/icon.png` (1024), `assets/icon.ico` (16–256), `assets/icon.icns`, and the 256 px
bundled `src/net_info/icon.png`. Tk 8.6 loads PNG natively, so Pillow is a dev-only
dependency for icon generation; the frozen app bundles no Pillow.

### 9. Packaging mirrors the sibling pipeline with new names

- Linux: PyInstaller one-file binary → `.deb` and `.rpm` via
  `packaging/linux/build_packages.sh`; installs `/usr/bin/net-info`, desktop entry, and
  256 px icon; RPM disables `__os_install_post`.
- Windows: Inno Setup `packaging/windows/net-info.iss`, new AppId, `NetInfo.exe`,
  Start Menu shortcut, optional desktop shortcut, uninstaller.
- macOS: PyInstaller `Net Info.app` + `/Applications` symlink wrapped with `hdiutil`
  into `.dmg`.
- Asset names: `NetInfo-<version>-linux-<arch>.deb`, `...-linux-<arch>.rpm`,
  `NetInfo-<version>-windows-setup.exe`, `NetInfo-<version>-macos.dmg`.
- CI matrix: Ubuntu/Windows/macOS with Python 3.14; tests run on all three (Linux under
  `xvfb-run`); release job attaches only installer globs.

### 10. Version source of truth

`src/net_info/__init__.py` defines `__version__ = "0.1.0"`, `__author__`, `__email__`.
`pyproject.toml` and `config.AppConfig.version` duplicate it; `tests/test_version.py`
fails on mismatch. CI reads the version from the package for installer and asset names.

## Risks / Trade-offs

- **Command output differs by OS version/locale** → parsers accept fixtures and are
  best-effort; routes/DNS/neighbours have a primary path and section-level notes on
  failure; Wi-Fi is optional. Windows PowerShell JSON avoids localized text.
- **Privileges** → unprivileged runs may show fewer PIDs/connections; `AccessDenied` is
  reported as a note, never silently dropped or escalated.
- **100% branch coverage with platform branches** → platform name, psutil module, command
  runner, and proc paths are injected; tests exercise every branch with fakes.
- **UI tests on headless Linux** → tests create a real Tk root and skip only if Tk cannot
  start; CI runs Linux under `xvfb-run`.
- **Unsigned installers** → README states SmartScreen/Gatekeeper warnings explicitly.
- **No Pillow at runtime** → About icon uses `tk.PhotoImage` PNG loading; dev extra
  carries Pillow for `tools/generate_icon.py`.

## Migration Plan

Not applicable: greenfield project. First release `v0.1.0` publishes all four installers
after merging `feat/initial-app` into `master`.

# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in
this repository.

## Commands

Development install (runtime dependency is `psutil`; `Pillow` is dev-only for the icon
generator):

```bash
pip install -e ".[dev]"
```

If the repository has a local `.venv`, use `.venv/bin/python` / `.venv/bin/pytest`.

Run from source:

```bash
python main.py
python -m net_info
net-info            # after installation
```

Tests:

```bash
make test
python -m pytest -q
python -m pytest tests/application/test_report.py -v
```

Tests create a real Tk root and skip only when Tk cannot start. On headless Linux run
them under `xvfb-run -a`.

Build:

```bash
make icon            # regenerate assets/icon.{png,ico,icns}, bundled icons, packaging icon
make pyinstaller     # one-file local build
```

CI (`.github/workflows/build.yml`) runs tests on Ubuntu, Windows, and macOS with Python
3.14 (Linux under `xvfb-run`; macOS with `--no-cov`), builds PyInstaller binaries and
the platform installers, and publishes a release when a `v*` tag is pushed.

## Architecture

One bounded context, **Network Inventory**, in four layers:

```
ui  ──────────────┐
infrastructure ───┼──► application ──► domain
```

- `src/net_info/domain/models.py` — frozen value objects (`IpAddress`,
  `NetworkInterface`, `Route`, `DnsConfig`, `TrafficCounters`, `ProcessRef`,
  `SocketEndpoint`, `Connection`, `ListeningSocket`, `Neighbor`, `WifiLink`, `HostInfo`),
  `CollectionNote`, `NetworkSnapshot`, `CollectionResult`. No I/O, psutil, or Tkinter.
- `src/net_info/domain/release.py` — `Version`, `PlatformTarget`, `ReleaseAsset`,
  `Release`, `UpdateInfo`, `select_download_url`.
- `src/net_info/application/` — ports (`NetworkCollector`, `ReportWriter`, `ReleaseFeed`)
  and use cases: `CollectNetworkSnapshot`, `render_txt_report` /
  `suggest_report_filename`, `ExportTxtReport`, `CheckForUpdates`.
- `src/net_info/infrastructure/` — `SystemNetworkCollector` (psutil + OS adapters),
  pure parsers in `platform_adapters.py`, `SubprocessRunner`,
  `GitHubReleaseFeed`, `SettingsStore`, `FileReportWriter`, `open_url`,
  `current_target` / `linux_package_kind`.
- `src/net_info/ui/` — `MainWindow`, sortable `table.py`, `dialogs.py` (About, Update,
  Message), `i18n.py` + `locales/{en,ru}.json`, `icon.py`, `positioning.py`,
  `logging_config.py`.
- `src/net_info/app.py` — composition root and `main()`.

## Invariants

- **Dependency direction is inward.** Domain imports only the standard library;
  application imports domain; infrastructure implements ports; UI calls use cases.
  `domain` and `application` must not import Tkinter or psutil.
- **Collection is read-only and unprivileged.** Never edit network configuration, never
  elevate, and never open network connections during snapshot collection.
- **A failed section is a note, not a crash.** Each section is collected independently;
  `CollectionNote(section, message)` records the failure and the section stays empty.
  Wi-Fi is optional and never produces a note.
- **Worker threads never touch Tk.** Collection and update checks run in daemon threads
  and deliver events through `queue.Queue`, drained by `_poll_events` via `root.after`.
- **Network access lives only in `GitHubReleaseFeed`** and only while a check runs;
  only `https://` URLs are opened by `open_url`.
- **No hardcoded user-visible text.** Menus, labels, tabs, statuses, dialogs, column
  headings, and file-dialog titles go through `tr()`. Logs and README stay English.
- **Report is complete and deterministic.** `render_txt_report` always emits every
  section in fixed order; empty sections render `(none)`; output is UTF-8 with LF.
- **The icon PNG is loaded by Tk directly.** No Pillow at runtime; `Pillow` is only in
  the dev extra for `tools/generate_icon.py`.
- **Bundled resources resolve from the package directory.** `src/net_info/icon.png`,
  `src/net_info/about_icon.png`, and `ui/locales/*.json` are declared in
  `[tool.setuptools.package-data]` and bundled with `--collect-data=net_info`.
- **Version consistency.** `src/net_info/__init__.py`, `config.AppConfig.version`,
  `pyproject.toml`, and the README heading carry the same version;
  `tests/test_version.py` enforces it.

## Adding a UI string

1. Add the key to `src/net_info/ui/locales/en.json`.
2. Add the same key with identical `{placeholders}` to `ru.json`;
   `tests/ui/test_i18n.py` enforces identical keys and placeholders.
3. Call `tr("section.key", **kwargs)` with symbolic keys.

## Adding a snapshot section

1. Add fields/value objects in `domain/models.py` and a field on `NetworkSnapshot`.
2. Collect it in `infrastructure/system_collector.py` (and a pure parser in
   `platform_adapters.py` when needed), wrapped by `_safe_section`.
3. Render it in `application/report.py`, add a tab in `ui/main_window.py`, and add
   strings to both catalogs.
4. Extend `tests/` for parser, collector, report, and main window.

## Packaging and icons

- Build-time icons: `assets/icon.png` (Linux), `assets/icon.ico` (Windows),
  `assets/icon.icns` (macOS). The bundled window icon is `src/net_info/icon.png`; the
  96 px About dialog icon is `src/net_info/about_icon.png`.
- Linux installers are `.deb` and `.rpm` built by `packaging/linux/build_packages.sh`;
  both install `/usr/bin/net-info`, `net-info.desktop`, and a 256 px hicolor icon. The
  RPM spec disables `__os_install_post` so the one-file payload is not stripped.
- Windows installer is Inno Setup `packaging/windows/net-info.iss`, producing
  `NetInfo-<version>-windows-setup.exe`.
- macOS installer is `NetInfo-<version>-macos.dmg` containing `Net Info.app` and an
  `/Applications` symlink.
- Release assets are installers only; do not upload raw PyInstaller binaries or `.app`
  internals.
- Installers are unsigned; README states the SmartScreen/Gatekeeper warnings.

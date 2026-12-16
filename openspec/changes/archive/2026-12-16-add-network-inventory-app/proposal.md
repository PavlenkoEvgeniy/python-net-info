# Proposal

## Why

Users need one place to inspect the complete network state of a desktop machine —
interfaces, addresses, routes, DNS, sockets, neighbours, Wi-Fi link, and traffic counters
— without remembering platform-specific commands. The project starts from an empty
directory and must ship as a cross-platform desktop application with installers, an
About dialog, and update checks comparable to the sibling `python-image-manipulator`
project.

## What Changes

- Create the `net-info` Python package using a layered DDD structure: pure domain models
  and release policies, application use cases and ports, infrastructure adapters for
  psutil/OS commands/files, and a Tkinter UI adapter.
- Collect a point-in-time network snapshot on startup and on demand (Refresh/F5), running
  collection off the UI thread and degrading gracefully when a section needs privileges
  or an unavailable tool.
- Present the snapshot in a tabbed window: Summary, Interfaces, Connections, Listening,
  Routes, DNS, Neighbors, Wi-Fi, and Traffic; tables are sortable.
- Export the complete snapshot to a UTF-8 `.txt` report through a save dialog.
- Provide an About dialog and a Help menu with manual and automatic (persisted) update
  checks against the latest GitHub release of `PavlenkoEvgeniy/python-net-info`.
- Provide English and Russian interface languages with OS-locale detection and a
  restart-to-apply language switch.
- Generate the application icon (PNG/ICO/ICNS) from a reproducible script.
- Add packaging for Linux (`.deb`, `.rpm`), Windows (Inno Setup `setup.exe`), and macOS
  (`.dmg`), with GitHub Actions building tests and installers on three runners and
  publishing a release on `v*` tags.
- Initialize the public repository, documentation, glossary, ADRs, and OpenSpec specs.

## Capabilities

### New Capabilities

- `network-inventory`: collection and presentation of host, interface, address, route,
  DNS, socket, neighbour, Wi-Fi, and traffic information.
- `report-export`: saving the complete snapshot as a plain-text report.
- `update-check`: optional automatic and manual checks of the latest GitHub release,
  version comparison, per-platform asset selection, and persisted preference.
- `application-shell`: main window structure, menus, language switching, About dialog,
  and settings persistence.
- `desktop-distribution`: icon set, installers for three platforms, CI build matrix,
  release assets, and unsigned-installer documentation.

### Modified Capabilities

<!-- None: this is the first change in a new repository. -->

## Impact

- Code: new `src/net_info/**` package, `main.py`, `tools/generate_icon.py`, packaging
  scripts, and a pytest suite organized by layer.
- Configuration: `pyproject.toml`, `requirements.txt`, `Makefile`, `.gitignore`,
  `.github/workflows/build.yml`, `openspec/`, `GLOSSARY.md`, `docs/adr/`, `README.md`.
- Runtime: Python 3.9+, Tkinter, `psutil`; update checks use `urllib` and `webbrowser`.
- Assets: generated `assets/icon.{png,ico,icns}` and bundled `src/net_info/icon.png`.
- Version: initial `0.1.0`.

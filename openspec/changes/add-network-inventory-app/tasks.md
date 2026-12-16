# Tasks

## 1. Domain layer

- [ ] 1.1 Create `domain/models.py` with frozen network value objects, `NetworkSnapshot`,
  `CollectionResult`, and `CollectionNote`; verify in `tests/domain/test_models.py`
  formatting helpers and immutability.
- [ ] 1.2 Create `domain/release.py` with `Version`, `PlatformTarget`, `ReleaseAsset`,
  `Release`, `UpdateInfo`, and `select_download_url`; verify in
  `tests/domain/test_release.py` version parsing/comparison and asset preference order.

## 2. Application layer

- [ ] 2.1 Create `application/ports.py`, `application/collect_snapshot.py`,
  `application/report.py`, `application/export_report.py`, and
  `application/check_for_updates.py`; verify collection delegation, report rendering
  (all sections, empty sections, notes, filename suggestion), export writing, and update
  comparison in `tests/application/`.

## 3. Infrastructure layer

- [ ] 3.1 Create `infrastructure/command_runner.py`, `infrastructure/platform_adapters.py`,
  and `infrastructure/system_collector.py`: psutil snapshot collection, Linux proc/resolv
  parsers, macOS netstat/scutil/arp/networksetup parsers, Windows PowerShell/netsh
  parsers, socket classification, process names, graceful notes; verify every parser and
  collector branch with fakes and fixtures in `tests/infrastructure/`.
- [ ] 3.2 Create `infrastructure/github_release_feed.py`, `infrastructure/platform_info.py`,
  and `infrastructure/browser.py`; verify payload parsing, HTTPS/timeout/size guard,
  target mapping, deb/rpm detection, and URL opening in `tests/infrastructure/`.
- [ ] 3.3 Create `infrastructure/settings_store.py` and `infrastructure/report_writer.py`;
  verify defaults, round-trip, corrupt/invalid files, atomic write, and UTF-8 newline
  output in `tests/infrastructure/`.

## 4. UI layer

- [ ] 4.1 Create `ui/i18n.py`, `ui/locales/en.json`, `ui/locales/ru.json`; verify
  translation, fallback, placeholder formatting, OS-locale detection, and identical
  catalog keys/placeholders in `tests/ui/test_i18n.py`.
- [ ] 4.2 Create `ui/icon.py`, `ui/positioning.py`, `ui/dialogs.py`, `ui/table.py`; verify
  icon path/loading, centered geometry, About/Update/Message dialogs, and sortable table
  in `tests/ui/`.
- [ ] 4.3 Create `ui/main_window.py` and `ui/app.py`; verify tabs, rendering every
  section, background collection, refresh, save-as-TXT flow, language switch, automatic
  update toggle, manual/automatic update checks, and menus in `tests/ui/test_main_window.py`.
- [ ] 4.4 Create `ui/logging_config.py` and verify rotating/file logging in
  `tests/ui/test_logging_config.py`.

## 5. Assets and packaging

- [ ] 5.1 Add `tools/generate_icon.py`, generate `assets/icon.{png,ico,icns}` and
  `src/net_info/icon.png`; verify files exist and icon test loads the bundled PNG.
- [ ] 5.2 Add `packaging/linux/{build_packages.sh,net-info.spec,net-info.desktop,net-info.png}`,
  `packaging/windows/net-info.iss`, and the macOS disk-image step; verify `bash -n` and a
  local `.deb` build.
- [ ] 5.3 Add `pyproject.toml`, `requirements.txt`, `Makefile`, `main.py`, `.gitignore`,
  `LICENSE.md`, `README.md`, `GLOSSARY.md`, `docs/adr/0001-layered-ddd-structure.md`, and
  `tests/test_version.py`; verify editable install and version consistency.

## 6. CI, release and OpenSpec

- [ ] 6.1 Add `.github/workflows/build.yml` mirroring the sibling pipeline with Net Info
  artifact names; verify YAML parses and local PyInstaller smoke build starts.
- [ ] 6.2 Run the full suite with 100% branch coverage; fix all failures.
- [ ] 6.3 Create public GitHub repository `PavlenkoEvgeniy/python-net-info`, push
  `master` and `feat/initial-app`, open and merge PR, tag `v0.1.0`, push tag, and confirm
  the release job publishes all four installer families.
- [ ] 6.4 Archive this change into `openspec/changes/archive/2026-12-16-add-network-inventory-app/`
  and copy the capability specs into `openspec/specs/`.

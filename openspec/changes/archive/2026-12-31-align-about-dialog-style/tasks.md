# Tasks

## 1. About icon asset

- [x] 1.1 Generate a 96 px `src/net_info/about_icon.png` from `tools/generate_icon.py` (add `PACKAGE_ABOUT_SIZE = 96` and write the file) and verify `make icon` reproduces it
- [x] 1.2 Load the bundled 96 px About icon in `load_about_icon` (keeping the `(master, size=96)` signature) and update `tests/ui/test_icon.py`; verify icon tests pass

## 2. About dialog and positioning

- [x] 2.1 Change `about.title` in both catalogs to use `{name}` and format it in `AboutDialog` with `config.name`; verify `tests/ui/test_dialogs.py` and `tests/ui/test_i18n.py` pass
- [x] 2.2 Use a `ui_font` helper in the About and Message dialogs and switch `AboutDialog` to the 96 px icon; verify dialog tests pass
- [x] 2.3 Port sibling `center_over_parent` (keyword-only, size + root coordinates, `_align_client`) and update `tests/ui/test_positioning.py`; verify positioning tests pass
- [x] 2.4 Add `about_icon.png` to `pyproject.toml` package data, update `CLAUDE.md` docs, and verify `python -m pytest -q` passes with 100% coverage

## Workflow follow-up

- Sync the spec delta into `openspec/specs/application-shell/spec.md` and archive the change after verification.

# Proposal

## Why

The About dialog was ported from the sibling `python-image-manipulator` project but
drifted from it: the icon is scaled with integer subsampling to 128 px instead of the
sibling's 96 px, the window title hardcodes the product name in both catalogs instead
of formatting `{name}` from configuration, and centering does not correct for window
manager frame offsets the way the sibling's positioning helper does. The
`application-shell` spec promises the About dialog mirrors the sibling product.

## What Changes

- Bundle a 96 px About icon generated from the same artwork by `tools/generate_icon.py`
  and load it directly with Tk (no Pillow at runtime).
- Format the About window title from the localized `about.title` template with the
  configured product name.
- Align dialog fonts with the sibling's `ui_font` helper and port the sibling's
  `center_over_parent` size, root-coordinate, and window-frame alignment behavior.
- Update catalog strings, packaging data, docs, and tests for the new icon and title.

## Capabilities

### New Capabilities

### Modified Capabilities

- `application-shell`: the About dialog requirement is refined to require the 96 px
  bundled icon, a localized title containing the configured product name, and centering
  over the parent window.

## Impact

- `src/net_info/ui/dialogs.py`, `src/net_info/ui/icon.py`,
  `src/net_info/ui/positioning.py`, `src/net_info/ui/locales/{en,ru}.json`.
- `src/net_info/about_icon.png` (new bundled asset), `tools/generate_icon.py`,
  `pyproject.toml` package data, `CLAUDE.md`.
- `tests/ui/test_dialogs.py`, `tests/ui/test_icon.py`, `tests/ui/test_positioning.py`.

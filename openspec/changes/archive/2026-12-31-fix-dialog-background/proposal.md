# Proposal

## Why

On Windows the Net Info About dialog shows grey rectangles behind the logo and the
description text. The main window forces the ttk `clam` theme (`#dcdad5` frame
background), while plain `tk.Label` widgets default to the native system button colour.
The message dialog icon label has the same mismatch.

## What Changes

- Resolve the dialog frame background from the active ttk style and apply it to every
  plain `tk.Label` inside the About and message dialogs (logo, product name,
  description, message icon).
- Keep the sibling layout, fonts, 96 px icon, and localized title template unchanged.
- Bump the package version to 0.2.1.

## Capabilities

### New Capabilities

### Modified Capabilities

- `application-shell`: the About dialog SHALL paint its plain label backgrounds with the
  active ttk frame background, and message dialogs SHALL show an icon label with the
  same background.

## Impact

- Code: `src/net_info/ui/dialogs.py`.
- Tests: `tests/ui/test_dialogs.py`.
- Version: `0.2.1` in `__init__.py`, `config.py`, `pyproject.toml`, and `README.md`.

# Design

## Context

The main window calls `ttk.Style(self.root).theme_use("clam")`. Under `clam` a
`ttk.Frame` paints `#dcdad5`, whereas a plain `tk.Label` keeps the native
`SystemButtonFace` colour. The About dialog and MessageDialog use plain `tk.Label` for
the logo, product name, description, and message icon, which renders as lighter grey
rectangles on top of the dialog frame.

## Decision

Add `_dialog_background(widget)` in `ui/dialogs.py` that returns
`ttk.Style(widget).lookup("TFrame", "background") or widget.cget("background")`, and
pass `background=_dialog_background(...)` to those four `tk.Label` instances. ttk
labels and separators already follow the theme.

## Consequences

- The About and message dialogs look uniform under `clam` on every platform.
- The fix does not depend on switching themes, so the rest of the window is unchanged.
- Tests assert that the plain labels use the ttk frame background colour.

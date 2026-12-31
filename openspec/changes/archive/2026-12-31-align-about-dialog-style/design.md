# Design

## Context

See proposal.md for motivation. The sibling `python-image-manipulator` About dialog
uses a 96 px LANCZOS-resized icon via Pillow, `ui_font` tuples, and a
`center_over_parent` helper that takes keyword-only arguments, sets both size and
position, and corrects for window managers that position the frame rather than the
client area. Net Info must not depend on Pillow at runtime and loads PNG with Tk's
native photo support.

## Goals / Non-Goals

**Goals:**

- Match the sibling About dialog's visual proportions (96 px icon) and title behavior.
- Honor the existing invariant that Tk loads the PNG directly, with Pillow only at
  icon-generation time.
- Keep positioning helpers testable without a display.

**Non-Goals:**

- Replacing Tk fonts with Pillow-rendered images or adding language-specific font
  catalogs; Net Info supports `en` and `ru`, which Tk renders with its default family.
- Changing the main window or other dialogs.

## Decisions

- **Pre-rendered About icon**: `tools/generate_icon.py` emits `about_icon.png` at
  96 px with LANCZOS resampling into `src/net_info/`; `load_about_icon` loads that
  file directly with Tk. Alternative of runtime subsampling gives 128 px (256/2) and
  not the sibling's 96 px; bundling a Pillow at runtime violates the no-Pillow
  invariant.
- **Title template**: `about.title` becomes `"About {name}"` / `"О программе {name}"`
  and the dialog calls `tr("about.title", name=config.name)`, matching the sibling and
  keeping the product name in one place.
- **Fonts**: add a module-level `ui_font(size, weight=None)` in `dialogs.py` that
  reads the active Tk default family, mirroring the sibling call sites without
  introducing a separate font-catalog module.
- **Positioning**: port the sibling `center_over_parent` behavior — keyword-only
  `window`/`parent`, compute size from `winfo_reqwidth/reqheight`, place relative to
  `parent.winfo_width/height/rootx/rooty` via a `centered_origin` helper (replacing the
  old geometry-string parser so negative multi-monitor coordinates survive), then
  correct any mapped-window offset with `_align_client`. `_align_client` runs only when
  the window is mapped, so headless/withdrawn tests stay deterministic.
- **Alternatives considered**: calling the sibling package directly (not a dependency
  and would couple products), adding Pillow as a runtime dependency (rejected by the
  architecture invariant).

## Risks / Trade-offs

- [`window.update()` inside `_align_client` can process user events] → it runs before
  `grab_set` only on mapped windows, same as the parent project's proven dialog code.
- [Extra bundled asset must ship in frozen builds] → add `about_icon.png` to
  `[tool.setuptools.package-data]`; existing `--collect-data=net_info` copies it.
- [Tests that monkeypatch `load_about_icon` rely on the signature] → keep the
  `(master, size=96)` signature.

## Migration Plan

No migration; visual and positioning change ships with the next release.

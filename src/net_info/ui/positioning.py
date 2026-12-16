"""Center dialogs over their parent window."""

from __future__ import annotations

import re
from typing import Tuple

_GEOMETRY_RE = re.compile(r"^(\d+)x(\d+)([+-]\d+)([+-]\d+)$")


def centered_geometry(
    parent_geometry: str, window_width: int, window_height: int
) -> Tuple[int, int]:
    """Compute the top-left corner for a window centered on the parent."""
    match = _GEOMETRY_RE.match(parent_geometry or "")
    if match is None:
        return 0, 0
    parent_w, parent_h, parent_x, parent_y = (int(part) for part in match.groups())
    x = parent_x + (parent_w - window_width) // 2
    y = parent_y + (parent_h - window_height) // 2
    return max(0, x), max(0, y)


def center_over_parent(window, parent) -> None:
    """Place ``window`` centered over ``parent``."""
    window.update_idletasks()
    width = window.winfo_reqwidth()
    height = window.winfo_reqheight()
    x, y = centered_geometry(parent.winfo_geometry(), width, height)
    window.geometry(f"+{x}+{y}")

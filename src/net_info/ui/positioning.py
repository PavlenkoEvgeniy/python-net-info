"""Center dialogs over their parent window."""

from __future__ import annotations

from typing import Optional, Tuple


def centered_origin(
    container_size: Tuple[int, int], window_size: Tuple[int, int]
) -> Tuple[int, int]:
    """Compute the origin that centers a window inside a container."""
    x = (container_size[0] - window_size[0]) // 2
    y = (container_size[1] - window_size[1]) // 2
    return x, y


def center_over_parent(
    *,
    window,
    parent,
    width: Optional[int] = None,
    height: Optional[int] = None,
) -> None:
    """Position a window centered over its parent window.

    Arguments are keyword-only on purpose: swapping the window and its
    parent moves the main window instead of the dialog.
    """
    window.update_idletasks()
    w = width if width is not None else window.winfo_reqwidth()
    h = height if height is not None else window.winfo_reqheight()
    x, y = centered_origin((parent.winfo_width(), parent.winfo_height()), (w, h))
    x += parent.winfo_rootx()
    y += parent.winfo_rooty()
    window.geometry(f"{w}x{h}+{x}+{y}")
    _align_client(window, x, y, w, h)


def _align_client(window, x: int, y: int, width: int, height: int) -> None:
    """Correct for window managers that position the frame, not the client."""
    window.update()
    if not window.winfo_ismapped():
        return
    error_x = x - window.winfo_rootx()
    error_y = y - window.winfo_rooty()
    if error_x or error_y:
        window.geometry(f"{width}x{height}+{x + error_x}+{y + error_y}")
        window.update()

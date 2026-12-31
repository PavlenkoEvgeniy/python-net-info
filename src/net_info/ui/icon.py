"""Load the bundled application icon with Tk's native PNG support."""

from __future__ import annotations

import logging
import tkinter as tk
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

ICON_PIXELS = 256
ABOUT_ICON_PIXELS = 96


def package_icon_path() -> Path:
    """Return the path to the bundled 256 px PNG icon."""
    return Path(__file__).resolve().parent.parent / "icon.png"


def about_icon_path() -> Path:
    """Return the path to the bundled 96 px About dialog icon."""
    return Path(__file__).resolve().parent.parent / "about_icon.png"


def load_window_icon(root: tk.Misc) -> Optional[tk.PhotoImage]:
    """Set the root window icon, keeping the image alive on the root."""
    try:
        photo = tk.PhotoImage(master=root, file=str(package_icon_path()))
    except tk.TclError as exc:
        logger.warning("Could not load the window icon: %s", exc)
        return None
    root.iconphoto(True, photo)
    setattr(root, "_net_info_icon", photo)
    return photo


def load_about_icon(
    master: tk.Misc, size: int = ABOUT_ICON_PIXELS
) -> Optional[tk.PhotoImage]:
    """Load the bundled 96 px About icon, subsampling when a smaller size is asked."""
    try:
        photo = tk.PhotoImage(master=master, file=str(about_icon_path()))
    except tk.TclError as exc:
        logger.warning("Could not load the About dialog icon: %s", exc)
        return None
    factor = max(1, ABOUT_ICON_PIXELS // max(1, size))
    if factor > 1:
        photo = photo.subsample(factor, factor)
    return photo

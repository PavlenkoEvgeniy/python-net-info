"""Load the bundled application icon with Tk's native PNG support."""

from __future__ import annotations

import logging
import tkinter as tk
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

ICON_PIXELS = 256


def package_icon_path() -> Path:
    """Return the path to the bundled 256 px PNG icon."""
    return Path(__file__).resolve().parent.parent / "icon.png"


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


def load_about_icon(master: tk.Misc, size: int = 128) -> Optional[tk.PhotoImage]:
    """Load the bundled icon scaled down with integer subsampling."""
    try:
        photo = tk.PhotoImage(master=master, file=str(package_icon_path()))
    except tk.TclError as exc:
        logger.warning("Could not load the About dialog icon: %s", exc)
        return None
    factor = max(1, ICON_PIXELS // max(1, size))
    if factor > 1:
        photo = photo.subsample(factor, factor)
    return photo

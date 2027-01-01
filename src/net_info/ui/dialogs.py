"""Modal dialogs: About, update prompt, and messages."""

from __future__ import annotations

import logging
import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk

from .. import __author__, __email__, __version__
from ..config import config
from ..infrastructure.browser import open_url
from .i18n import tr
from .icon import load_about_icon
from .positioning import center_over_parent

logger = logging.getLogger(__name__)


def _dialog_background(widget: tk.Misc) -> str:
    """Return the active ttk frame background for plain tk.Label widgets."""
    return (
        ttk.Style(widget).lookup("TFrame", "background")
        or widget.cget("background")
    )


def _family() -> str:
    return str(tkfont.nametofont("TkDefaultFont").actual("family"))


def ui_font(size: int, weight: str = ""):
    """Build a Tk font tuple in the active UI family."""
    family = _family()
    if weight:
        return (family, size, weight)
    return (family, size)


class AboutDialog:
    """About dialog mirroring the sibling product's layout."""

    def __init__(self, parent: tk.Misc) -> None:
        self.window = tk.Toplevel(parent)
        self.window.title(tr("about.title", name=config.name))
        self.window.resizable(False, False)
        self.window.transient(parent)
        self.window.withdraw()
        self._create_content()
        self.window.deiconify()
        center_over_parent(window=self.window, parent=parent)
        self.window.bind("<Escape>", lambda event: self.window.destroy())
        self.window.grab_set()
        self.window.focus_set()

    def _create_content(self) -> None:
        frame = ttk.Frame(self.window, padding="24")
        frame.pack(fill=tk.BOTH, expand=True)
        background = _dialog_background(frame)

        photo = load_about_icon(self.window)
        if photo is not None:
            logo = tk.Label(
                frame, image=photo, borderwidth=0, background=background
            )
            logo.image = photo
            logo.pack(pady=(0, 4))

        tk.Label(
            frame,
            text=config.name,
            font=ui_font(16, "bold"),
            background=background,
        ).pack(pady=(0, 8))
        ttk.Label(frame, text=tr("about.version", version=__version__)).pack(
            pady=(0, 14)
        )
        ttk.Separator(frame, orient="horizontal").pack(fill=tk.X, pady=(0, 14))
        for key, kwargs in (
            ("about.license", {}),
            ("about.copyright", {}),
            ("about.author", {"author": __author__}),
            ("about.email", {"email": __email__}),
        ):
            ttk.Label(frame, text=tr(key, **kwargs)).pack(anchor=tk.W, pady=2)
        ttk.Separator(frame, orient="horizontal").pack(fill=tk.X, pady=14)
        tk.Label(
            frame,
            text=tr("about.description"),
            font=ui_font(9),
            wraplength=380,
            justify=tk.CENTER,
            background=background,
        ).pack(pady=(0, 14))
        self.close_button = ttk.Button(
            frame, text=tr("about.close"), command=self.window.destroy
        )
        self.close_button.pack()


class UpdateDialog:
    """Offer a direct download link for a newer release."""

    def __init__(self, parent: tk.Misc, info) -> None:
        self.info = info
        self.window = tk.Toplevel(parent)
        self.window.title(tr("dialog.update.title"))
        self.window.resizable(False, False)
        self.window.transient(parent)
        self.window.withdraw()
        frame = ttk.Frame(self.window, padding="20")
        frame.pack(fill=tk.BOTH, expand=True)
        self.message_label = ttk.Label(
            frame,
            text=tr(
                "dialog.update.message",
                version=info.version,
                current=__version__,
            ),
            wraplength=420,
            justify=tk.LEFT,
        )
        self.message_label.pack(anchor=tk.W)
        self.url_label = ttk.Label(
            frame,
            text=info.download_url,
            foreground="#1b6ec2",
            wraplength=420,
            justify=tk.LEFT,
        )
        self.url_label.pack(anchor=tk.W, pady=(10, 16))
        buttons = ttk.Frame(frame)
        buttons.pack(fill=tk.X)
        self.download_button = ttk.Button(
            buttons, text=tr("dialog.update.download"), command=self._download
        )
        self.download_button.pack(side=tk.LEFT)
        ttk.Button(
            buttons, text=tr("dialog.update.later"), command=self.window.destroy
        ).pack(side=tk.RIGHT)
        self.window.deiconify()
        center_over_parent(window=self.window, parent=parent)
        self.window.bind("<Escape>", lambda event: self.window.destroy())
        self.window.grab_set()
        self.download_button.focus_set()

    def _download(self) -> None:
        url = self.info.download_url
        if not url.startswith("https://"):
            url = self.info.release_url
        if not open_url(url):
            logger.warning("Could not open the download page: %s", url)
        self.window.destroy()


class MessageDialog:
    """Modal message dialog centered over its parent window."""

    _STYLES = {
        "error": ("✖", "#b3261e"),
        "warning": ("⚠", "#b36b00"),
        "info": ("ℹ", "#1b6ec2"),
    }

    def __init__(self, parent: tk.Misc, level: str, title: str, message: str) -> None:
        self.window = tk.Toplevel(parent)
        self.window.title(title)
        self.window.resizable(False, False)
        self.window.transient(parent)
        icon_text, color = self._STYLES[level]
        frame = ttk.Frame(self.window, padding="20")
        frame.pack(fill=tk.BOTH, expand=True)
        body = ttk.Frame(frame)
        body.pack()
        tk.Label(
            body,
            text=icon_text,
            fg=color,
            font=ui_font(24),
            background=_dialog_background(body),
        ).pack(side=tk.LEFT, padx=(0, 12))
        ttk.Label(body, text=message, wraplength=360, justify=tk.LEFT).pack(
            side=tk.LEFT
        )
        self.ok_button = ttk.Button(
            frame, text=tr("dialog.ok"), command=self.window.destroy, width=10
        )
        self.ok_button.pack(pady=(16, 0))
        center_over_parent(window=self.window, parent=parent)
        self.window.bind("<Escape>", lambda event: self.window.destroy())
        self.window.grab_set()
        self.ok_button.focus_set()

    @classmethod
    def show_error(cls, title: str, message: str, parent: tk.Misc) -> "MessageDialog":
        """Show an error message dialog."""
        return cls(parent, "error", title, message)

    @classmethod
    def show_warning(
        cls, title: str, message: str, parent: tk.Misc
    ) -> "MessageDialog":
        """Show a warning message dialog."""
        return cls(parent, "warning", title, message)

    @classmethod
    def show_info(cls, title: str, message: str, parent: tk.Misc) -> "MessageDialog":
        """Show an information dialog."""
        return cls(parent, "info", title, message)

"""Sortable ttk.Treeview table widget."""

from __future__ import annotations

import tkinter as tk
from dataclasses import dataclass
from tkinter import ttk
from typing import List, Optional, Sequence, Tuple

from .i18n import tr


@dataclass(frozen=True)
class Column:
    """One table column."""

    key: str
    title_key: str
    width: int = 120
    numeric: bool = False


class SortableTable(ttk.Frame):
    """A Treeview with headings that sort rows when clicked."""

    def __init__(self, parent: tk.Misc, columns: Sequence[Column]) -> None:
        super().__init__(parent)
        self.columns: Tuple[Column, ...] = tuple(columns)
        self._rows: List[Tuple[str, ...]] = []
        self._sort_index: Optional[int] = None
        self._sort_reverse = False

        self.tree = ttk.Treeview(
            self,
            columns=[column.key for column in self.columns],
            show="headings",
            selectmode="browse",
        )
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        hscrollbar = ttk.Scrollbar(self, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=scrollbar.set, xscrollcommand=hscrollbar.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        hscrollbar.grid(row=1, column=0, sticky="ew")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)

        for index, column in enumerate(self.columns):
            self.tree.column(
                column.key,
                width=column.width,
                minwidth=40,
                anchor="e" if column.numeric else "w",
                stretch=True,
            )
            self.tree.heading(
                column.key,
                text=self._heading_text(index),
                command=lambda key=column.key: self.sort_by_key(key),
            )

    def _heading_text(self, index: int) -> str:
        text = tr(self.columns[index].title_key)
        if self._sort_index == index:
            text += " ▼" if self._sort_reverse else " ▲"
        return text

    def _refresh_headings(self) -> None:
        for index, column in enumerate(self.columns):
            self.tree.heading(column.key, text=self._heading_text(index))

    def set_rows(self, rows: Sequence[Sequence[object]]) -> None:
        """Replace all rows and re-apply the current sort."""
        self._rows = [tuple(str(cell) for cell in row) for row in rows]
        self._render()

    def _sorted_rows(self) -> List[Tuple[str, ...]]:
        if self._sort_index is None:
            return list(self._rows)
        index = self._sort_index
        column = self.columns[index]

        def key(row: Tuple[str, ...]):
            raw = row[index]
            if column.numeric:
                try:
                    return (0, float(raw), "")
                except ValueError:
                    return (1, 0.0, raw.lower())
            return (0, 0.0, raw.lower())

        return sorted(self._rows, key=key, reverse=self._sort_reverse)

    def _render(self) -> None:
        for item in self.tree.get_children():
            self.tree.delete(item)
        for index, row in enumerate(self._sorted_rows()):
            self.tree.insert("", "end", iid=f"row-{index}", values=row)

    def sort_by_key(self, key: str) -> None:
        """Sort by column key, toggling direction on repeated calls."""
        index = next(
            (i for i, column in enumerate(self.columns) if column.key == key), None
        )
        if index is None:
            raise KeyError(key)
        if self._sort_index == index:
            self._sort_reverse = not self._sort_reverse
        else:
            self._sort_index = index
            self._sort_reverse = False
        self._refresh_headings()
        self._render()

    def row_count(self) -> int:
        """Number of currently displayed rows."""
        return len(self.tree.get_children())

"""Main Net Info window and its background workers."""

from __future__ import annotations

import logging
import queue
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, ttk
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .. import __version__
from ..application.check_for_updates import CheckForUpdates
from ..application.collect_snapshot import CollectNetworkSnapshot
from ..application.export_report import ExportTxtReport
from ..application.report import suggest_report_filename
from ..config import config
from ..domain.models import (
    CollectionNote,
    CollectionResult,
    NetworkSnapshot,
)
from ..infrastructure.settings_store import Settings, SettingsStore
from .dialogs import AboutDialog, MessageDialog, UpdateDialog
from .i18n import LANGUAGE_NAMES, detect_system_language, set_language, tr
from .icon import load_window_icon
from .table import Column, SortableTable

logger = logging.getLogger(__name__)

POLL_INTERVAL_MS = 100


def uses_native_menubar() -> bool:
    """Return True on platforms where the native Tk menu bar renders reliably.

    Linux desktop environments (notably GNOME under XWayland) may hide the
    native Tk menu bar, so Linux keeps the embedded menu buttons.
    """
    return sys.platform.startswith("win") or sys.platform == "darwin"


def _endpoint_or_dash(endpoint) -> str:
    return str(endpoint) if endpoint is not None else "-"


def _or_dash(value: object) -> str:
    text = str(value)
    return text if text else "-"


class MainWindow:
    """Application main window."""

    def __init__(
        self,
        root: tk.Tk,
        collect_use_case: CollectNetworkSnapshot,
        export_report: ExportTxtReport,
        check_for_updates: CheckForUpdates,
        settings_store: SettingsStore,
        *,
        start_collection: bool = True,
        schedule_startup_check: bool = True,
    ) -> None:
        self.root = root
        self._collect_use_case = collect_use_case
        self._export_report = export_report
        self._check_for_updates = check_for_updates
        self._settings_store = settings_store

        self._settings = settings_store.load()
        effective_language = self._settings.language or detect_system_language()
        self.language = set_language(effective_language)

        self.snapshot: Optional[NetworkSnapshot] = None
        self.notes: Tuple[CollectionNote, ...] = ()
        self._events: "queue.Queue[Tuple[Any, ...]]" = queue.Queue()
        self._collection_running = False
        self._update_check_running = False
        self._closing = False
        self._startup_check_id: Optional[str] = None
        self._poll_id: Optional[str] = None
        self._about_dialog: Optional[AboutDialog] = None
        self._update_dialog: Optional[UpdateDialog] = None
        self._message_dialog: Optional[MessageDialog] = None

        self.root.title(f"{tr('app.title')} {__version__}")
        self.root.geometry(f"{config.window_width}x{config.window_height}")
        self.root.minsize(800, 500)
        self.root.rowconfigure(1, weight=1)
        self.root.columnconfigure(0, weight=1)
        ttk.Style(self.root).theme_use("clam")

        self._icon_photo = load_window_icon(root)
        self.status_var = tk.StringVar(master=root, value=tr("status.ready"))
        self.check_updates_var = tk.BooleanVar(
            master=root, value=self._settings.check_updates
        )
        self.language_var = tk.StringVar(master=root, value=self.language)

        self._build_menu()
        self._build_toolbar()
        self._build_status()
        self._build_tabs()
        self._set_save_enabled(False)
        self._set_refresh_enabled(True)

        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.root.bind("<F5>", lambda event: self.refresh())
        self.root.bind("<Control-s>", lambda event: self.save_report())
        self.root.bind("<Control-S>", lambda event: self.save_report())
        self._poll_id = self.root.after(POLL_INTERVAL_MS, self._poll_events)

        if start_collection:
            self.refresh()
        if schedule_startup_check and self.check_updates_var.get():
            self._startup_check_id = self.root.after(
                config.update_check_startup_delay_ms, self._maybe_check_updates
            )

    # --- Construction ---

    def _build_menu(self) -> None:
        self._native_menu = uses_native_menubar()
        if self._native_menu:
            self._menubar = tk.Menu(self.root, tearoff=0)
            menu_parent = self._menubar
        else:
            self._menubar = ttk.Frame(self.root, padding=(4, 2))
            self._menubar.grid(row=0, column=0, sticky="ew")
            menu_parent = self.root

        self._file_menu = tk.Menu(menu_parent, tearoff=0)
        self._file_menu.add_command(
            label=tr("menu.file.save"), command=self.save_report
        )
        language_menu = tk.Menu(self._file_menu, tearoff=0)
        for code, name in LANGUAGE_NAMES:
            language_menu.add_radiobutton(
                label=name,
                value=code,
                variable=self.language_var,
                command=self._on_language_selected,
            )
        self._file_menu.add_cascade(label=tr("menu.file.language"), menu=language_menu)
        self._file_menu.add_separator()
        self._file_menu.add_command(label=tr("menu.file.exit"), command=self.close)
        if self._native_menu:
            self._menubar.add_cascade(label=tr("menu.file"), menu=self._file_menu)
        else:
            ttk.Menubutton(
                self._menubar, text=tr("menu.file"), menu=self._file_menu
            ).pack(side=tk.LEFT)

        self._view_menu = tk.Menu(menu_parent, tearoff=0)
        self._view_menu.add_command(label=tr("menu.view.refresh"), command=self.refresh)
        if self._native_menu:
            self._menubar.add_cascade(label=tr("menu.view"), menu=self._view_menu)
        else:
            ttk.Menubutton(
                self._menubar, text=tr("menu.view"), menu=self._view_menu
            ).pack(side=tk.LEFT)

        self._help_menu = tk.Menu(menu_parent, tearoff=0)
        self._help_menu.add_command(
            label=tr("menu.help.check_updates"), command=self.check_updates_now
        )
        self._help_menu.add_checkbutton(
            label=tr("menu.help.check_updates_auto"),
            variable=self.check_updates_var,
            command=self._on_toggle_check_updates,
        )
        self._help_menu.add_separator()
        self._help_menu.add_command(label=tr("menu.help.about"), command=self.show_about)
        if self._native_menu:
            self._menubar.add_cascade(label=tr("menu.help"), menu=self._help_menu)
            self.root.config(menu=self._menubar)
        else:
            ttk.Menubutton(
                self._menubar, text=tr("menu.help"), menu=self._help_menu
            ).pack(side=tk.LEFT)

    def _build_toolbar(self) -> None:
        toolbar = ttk.Frame(self.root, padding=(8, 6))
        toolbar.grid(row=0, column=0, sticky="ew")
        self.refresh_button = ttk.Button(
            toolbar, text=tr("toolbar.refresh"), command=self.refresh
        )
        self.refresh_button.pack(side=tk.LEFT)
        self.save_button = ttk.Button(
            toolbar, text=tr("toolbar.save"), command=self.save_report
        )
        self.save_button.pack(side=tk.LEFT, padx=(8, 0))

    def _build_status(self) -> None:
        statusbar = ttk.Frame(self.root, padding=(8, 4))
        statusbar.grid(row=2, column=0, sticky="ew")
        self.status_label = ttk.Label(
            statusbar, textvariable=self.status_var, anchor="w"
        )
        self.status_label.pack(fill=tk.X, expand=True)

    def _build_tabs(self) -> None:
        self.notebook = ttk.Notebook(self.root)
        self.notebook.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 6))
        self.tables: Dict[str, SortableTable] = {}
        tab_specs = [
            (
                "summary",
                "tab.summary",
                [
                    Column("field", "column.summary.field", 180),
                    Column("value", "column.summary.value", 900),
                ],
            ),
            (
                "interfaces",
                "tab.interfaces",
                [
                    Column("name", "column.interface.name", 110),
                    Column("state", "column.interface.state", 110),
                    Column("mac", "column.interface.mac", 135),
                    Column("mtu", "column.interface.mtu", 55, numeric=True),
                    Column("speed", "column.interface.speed", 100, numeric=True),
                    Column("duplex", "column.interface.duplex", 70),
                    Column("ipv4", "column.interface.ipv4", 150),
                    Column("ipv6", "column.interface.ipv6", 190),
                    Column("flags", "column.interface.flags", 140),
                ],
            ),
            (
                "connections",
                "tab.connections",
                [
                    Column("protocol", "column.connection.protocol", 80),
                    Column("local", "column.connection.local", 180),
                    Column("remote", "column.connection.remote", 180),
                    Column("state", "column.connection.state", 110),
                    Column("pid", "column.connection.pid", 70, numeric=True),
                    Column("process", "column.connection.process", 150),
                ],
            ),
            (
                "listening",
                "tab.listening",
                [
                    Column("protocol", "column.listening.protocol", 80),
                    Column("local", "column.listening.local", 190),
                    Column("pid", "column.listening.pid", 70, numeric=True),
                    Column("process", "column.listening.process", 160),
                ],
            ),
            (
                "routes",
                "tab.routes",
                [
                    Column("destination", "column.route.destination", 170),
                    Column("gateway", "column.route.gateway", 150),
                    Column("interface", "column.route.interface", 120),
                    Column("metric", "column.route.metric", 80, numeric=True),
                    Column("flags", "column.route.flags", 100),
                    Column("family", "column.route.family", 80),
                ],
            ),
            (
                "dns",
                "tab.dns",
                [
                    Column("field", "column.dns.field", 180),
                    Column("value", "column.dns.value", 900),
                ],
            ),
            (
                "neighbors",
                "tab.neighbors",
                [
                    Column("address", "column.neighbor.address", 160),
                    Column("mac", "column.neighbor.mac", 160),
                    Column("interface", "column.neighbor.interface", 120),
                    Column("state", "column.neighbor.state", 120),
                ],
            ),
            (
                "wifi",
                "tab.wifi",
                [
                    Column("interface", "column.wifi.interface", 120),
                    Column("ssid", "column.wifi.ssid", 200),
                    Column("signal", "column.wifi.signal", 80),
                    Column("bssid", "column.wifi.bssid", 160),
                ],
            ),
            (
                "traffic",
                "tab.traffic",
                [
                    Column("interface", "column.traffic.interface", 120),
                    Column("received_bytes", "column.traffic.received_bytes", 130, numeric=True),
                    Column("sent_bytes", "column.traffic.sent_bytes", 130, numeric=True),
                    Column("received_packets", "column.traffic.received_packets", 130, numeric=True),
                    Column("sent_packets", "column.traffic.sent_packets", 130, numeric=True),
                    Column("errors_in", "column.traffic.errors_in", 90, numeric=True),
                    Column("errors_out", "column.traffic.errors_out", 90, numeric=True),
                    Column("drops_in", "column.traffic.drops_in", 90, numeric=True),
                    Column("drops_out", "column.traffic.drops_out", 90, numeric=True),
                ],
            ),
        ]
        for key, title_key, columns in tab_specs:
            table = SortableTable(self.notebook, columns)
            self.notebook.add(table, text=tr(title_key))
            self.tables[key] = table

    # --- Enable/disable ---

    def _set_save_enabled(self, enabled: bool) -> None:
        self.save_button.state(["!disabled"] if enabled else ["disabled"])
        self._file_menu.entryconfigure(
            0, state=tk.NORMAL if enabled else tk.DISABLED
        )

    def _set_refresh_enabled(self, enabled: bool) -> None:
        self.refresh_button.state(["!disabled"] if enabled else ["disabled"])

    # --- Collection ---

    def refresh(self) -> None:
        """Start a background snapshot collection."""
        if self._collection_running:
            return
        self._collection_running = True
        self._set_refresh_enabled(False)
        self.status_var.set(tr("status.collecting"))
        threading.Thread(target=self._collection_worker, daemon=True).start()

    def _collection_worker(self) -> None:
        try:
            result = self._collect_use_case.execute()
        except Exception as exc:
            logger.info("Collection failed: %s", exc)
            self._events.put(("collect", None, str(exc) or exc.__class__.__name__))
            return
        self._events.put(("collect", result, None))

    def _poll_events(self) -> None:
        if self._closing:
            return
        while True:
            try:
                event = self._events.get_nowait()
            except queue.Empty:
                break
            self._handle_event(event)
        if not self._closing:
            self._poll_id = self.root.after(POLL_INTERVAL_MS, self._poll_events)

    def _handle_event(self, event: Tuple[Any, ...]) -> None:
        kind = event[0]
        if kind == "collect":
            _, result, error = event
            self._on_collection_finished(result, error)
        elif kind == "update":
            _, manual, info, error = event
            self._on_update_result(manual, info, error)

    def _on_collection_finished(
        self, result: Optional[CollectionResult], error: Optional[str]
    ) -> None:
        self._collection_running = False
        self._set_refresh_enabled(True)
        if error:
            self.status_var.set(tr("status.collection_failed", error=error))
            self._message_dialog = MessageDialog.show_error(
                tr("dialog.error.collect_title"),
                tr("dialog.error.collect_message", error=error),
                parent=self.root,
            )
            return
        if result is not None:
            self.apply_collection_result(result)

    def apply_collection_result(self, result: CollectionResult) -> None:
        """Render a completed snapshot and enable export."""
        self.snapshot = result.snapshot
        self.notes = result.notes
        self._render_snapshot(result.snapshot, result.notes)
        self._set_save_enabled(True)
        self.status_var.set(
            tr(
                "status.collected",
                time=result.snapshot.host.captured_at.strftime("%H:%M:%S"),
                interfaces=len(result.snapshot.interfaces),
                connections=len(result.snapshot.connections),
            )
        )

    # --- Rendering ---

    def _set_table_rows(self, key: str, rows: Sequence[Sequence[str]]) -> None:
        table = self.tables[key]
        if not rows:
            cells = [tr("common.none")] + [""] * (len(table.columns) - 1)
            table.set_rows([cells])
        else:
            table.set_rows(rows)

    def _render_snapshot(
        self, snapshot: NetworkSnapshot, notes: Sequence[CollectionNote]
    ) -> None:
        host = snapshot.host
        summary_rows: List[Tuple[str, str]] = [
            (tr("summary.hostname"), host.hostname),
            (tr("summary.os"), f"{host.os_name} {host.os_version}".strip()),
            (
                tr("summary.captured"),
                host.captured_at.isoformat(sep=" ", timespec="seconds"),
            ),
            (tr("summary.interfaces"), str(len(snapshot.interfaces))),
            (tr("summary.connections"), str(len(snapshot.connections))),
            (tr("summary.listening"), str(len(snapshot.listening_sockets))),
            (tr("summary.routes"), str(len(snapshot.routes))),
            (tr("summary.neighbors"), str(len(snapshot.neighbors))),
            (tr("summary.wifi"), str(len(snapshot.wifi_links))),
            (tr("summary.notes"), str(len(notes))),
        ]
        for note in notes:
            summary_rows.append(
                (tr("summary.note_row", section=note.section), note.message)
            )
        self._set_table_rows("summary", summary_rows)

        interface_rows = []
        for interface in snapshot.interfaces:
            state = tr("state.up") if interface.is_up else tr("state.down")
            if interface.is_running:
                state = f"{state}, {tr('state.running')}"
            ipv4 = ", ".join(
                f"{address.address}/{address.prefix_length}"
                if address.prefix_length is not None
                else address.address
                for address in interface.ipv4_addresses
            )
            ipv6 = ", ".join(
                f"{address.address}/{address.prefix_length}"
                if address.prefix_length is not None
                else address.address
                for address in interface.ipv6_addresses
            )
            interface_rows.append(
                (
                    interface.name,
                    state,
                    _or_dash(interface.mac_address),
                    str(interface.mtu),
                    str(interface.speed_mbps),
                    _or_dash(interface.duplex),
                    ipv4 or "-",
                    ipv6 or "-",
                    _or_dash(interface.flags),
                )
            )
        self._set_table_rows("interfaces", interface_rows)

        connection_rows = []
        for connection in snapshot.connections:
            process = connection.process
            connection_rows.append(
                (
                    connection.protocol,
                    str(connection.local),
                    _endpoint_or_dash(connection.remote),
                    _or_dash(connection.state),
                    str(process.pid) if process else "-",
                    _or_dash(process.name) if process else "-",
                )
            )
        self._set_table_rows("connections", connection_rows)

        listening_rows = []
        for socket in snapshot.listening_sockets:
            process = socket.process
            listening_rows.append(
                (
                    socket.protocol,
                    str(socket.local),
                    str(process.pid) if process else "-",
                    _or_dash(process.name) if process else "-",
                )
            )
        self._set_table_rows("listening", listening_rows)

        route_rows = [
            (
                route.destination,
                _or_dash(route.gateway),
                _or_dash(route.interface),
                str(route.metric) if route.metric is not None else "-",
                _or_dash(route.flags),
                route.family,
            )
            for route in snapshot.routes
        ]
        self._set_table_rows("routes", route_rows)

        dns = snapshot.dns
        dns_rows = [
            (tr("dns.servers"), ", ".join(dns.servers) or tr("common.none")),
            (tr("dns.search"), ", ".join(dns.search_domains) or tr("common.none")),
        ]
        self._set_table_rows("dns", dns_rows)

        neighbor_rows = [
            (
                neighbor.address,
                _or_dash(neighbor.mac_address),
                _or_dash(neighbor.interface),
                _or_dash(neighbor.state),
            )
            for neighbor in snapshot.neighbors
        ]
        self._set_table_rows("neighbors", neighbor_rows)

        wifi_rows = [
            (
                _or_dash(link.interface),
                _or_dash(link.ssid),
                f"{link.signal_percent}%" if link.signal_percent is not None else "-",
                _or_dash(link.bssid),
            )
            for link in snapshot.wifi_links
        ]
        self._set_table_rows("wifi", wifi_rows)

        traffic_rows = [
            (
                counter.interface,
                str(counter.bytes_received),
                str(counter.bytes_sent),
                str(counter.packets_received),
                str(counter.packets_sent),
                str(counter.errors_in),
                str(counter.errors_out),
                str(counter.drops_in),
                str(counter.drops_out),
            )
            for counter in snapshot.traffic
        ]
        self._set_table_rows("traffic", traffic_rows)

    # --- Export ---

    def save_report(self) -> None:
        """Ask for a destination and export the current snapshot."""
        if self.snapshot is None:
            return
        initial = suggest_report_filename(
            self.snapshot.host.hostname, self.snapshot.host.captured_at
        )
        chosen = filedialog.asksaveasfilename(
            parent=self.root,
            title=tr("dialog.save.title"),
            initialfile=initial,
            defaultextension=".txt",
            filetypes=[
                (tr("dialog.save.filetype_txt"), "*.txt"),
                (tr("dialog.save.filetype_all"), "*.*"),
            ],
        )
        if not chosen:
            return
        try:
            destination = self._export_report.execute(
                self.snapshot, self.notes, Path(chosen)
            )
        except Exception as exc:
            logger.info("Could not save the report: %s", exc)
            self._message_dialog = MessageDialog.show_error(
                tr("dialog.error.save_title"),
                tr("dialog.error.save_message", error=exc),
                parent=self.root,
            )
            return
        self.status_var.set(tr("status.saved", path=str(destination)))

    # --- Settings and menus ---

    def _save_settings(self) -> None:
        try:
            self._settings_store.save(self._settings)
        except OSError as exc:
            logger.warning("Could not save settings: %s", exc)

    def _on_language_selected(self) -> None:
        selected = self.language_var.get()
        self._settings = Settings(
            language=selected,
            check_updates=bool(self.check_updates_var.get()),
        )
        self._save_settings()
        self._message_dialog = MessageDialog.show_info(
            tr("dialog.language.title"),
            tr("dialog.language.message"),
            parent=self.root,
        )

    def _on_toggle_check_updates(self) -> None:
        self._settings = Settings(
            language=self._settings.language,
            check_updates=bool(self.check_updates_var.get()),
        )
        self._save_settings()

    def show_about(self) -> None:
        """Show the About dialog."""
        self._about_dialog = AboutDialog(self.root)

    # --- Update checks ---

    def _maybe_check_updates(self) -> None:
        if not self.check_updates_var.get():
            return
        self._start_update_check(manual=False)

    def check_updates_now(self) -> None:
        """Run an update check requested from the Help menu."""
        self._start_update_check(manual=True)

    def _start_update_check(self, manual: bool) -> None:
        if self._update_check_running:
            return
        if not manual and not self.check_updates_var.get():
            return
        self._update_check_running = True
        if manual:
            self.status_var.set(tr("status.checking_updates"))
        threading.Thread(
            target=self._update_worker, args=(manual,), daemon=True
        ).start()

    def _update_worker(self, manual: bool) -> None:
        try:
            info = self._check_for_updates.execute()
        except Exception as exc:
            logger.info("Update check failed: %s", exc)
            self._events.put(("update", manual, None, str(exc) or exc.__class__.__name__))
            return
        self._events.put(("update", manual, info, None))

    def _on_update_result(self, manual: bool, info, error: Optional[str]) -> None:
        self._update_check_running = False
        checking_text = tr("status.checking_updates")
        if manual and self.status_var.get() == checking_text:
            self.status_var.set(tr("status.ready"))
        if error:
            if manual:
                self._message_dialog = MessageDialog.show_warning(
                    tr("dialog.update_failed.title"),
                    tr("dialog.update_failed.message", error=error),
                    parent=self.root,
                )
            return
        if info is not None:
            self._update_dialog = UpdateDialog(self.root, info)
        elif manual:
            self._message_dialog = MessageDialog.show_info(
                tr("dialog.update_latest.title"),
                tr("dialog.update_latest.message", version=__version__),
                parent=self.root,
            )

    # --- Lifecycle ---

    def close(self) -> None:
        """Cancel scheduled callbacks and destroy the window."""
        if self._closing:
            return
        self._closing = True
        for after_id in (self._startup_check_id, self._poll_id):
            if after_id is not None:
                self.root.after_cancel(after_id)
        self.root.destroy()

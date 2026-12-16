"""Pure plain-text report rendering over a network snapshot."""

from __future__ import annotations

import re
from datetime import datetime
from typing import Iterable, List, Sequence

from .. import __version__
from ..domain.models import (
    CollectionNote,
    Connection,
    DnsConfig,
    IpAddress,
    ListeningSocket,
    NetworkInterface,
    Neighbor,
    Route,
    TrafficCounters,
    WifiLink,
    NetworkSnapshot,
)

SEPARATOR = "=" * 80


def _table(headers: Sequence[str], rows: Iterable[Sequence[str]]) -> List[str]:
    row_list = [[str(cell) for cell in row] for row in rows]
    widths = [
        max([len(str(header))] + [len(row[index]) for row in row_list])
        for index, header in enumerate(headers)
    ]
    all_rows = [[str(header) for header in headers]] + row_list
    lines = [
        "  ".join(cell.ljust(widths[index]) for index, cell in enumerate(row)).rstrip()
        for row in all_rows
    ]
    rule = "  ".join("-" * width for width in widths)
    lines.insert(1, rule)
    return lines


def _section(title: str) -> List[str]:
    return [SEPARATOR, title.upper(), SEPARATOR]


def _or_dash(value: object) -> str:
    text = str(value)
    return text if text else "-"


def _format_address(address: IpAddress) -> str:
    prefix = f"/{address.prefix_length}" if address.prefix_length is not None else ""
    parts = [f"{address.family}: {address.address}{prefix}"]
    if address.netmask:
        parts.append(f"netmask {address.netmask}")
    if address.broadcast:
        parts.append(f"broadcast {address.broadcast}")
    return " ".join(parts)


def _render_interfaces(interfaces: Sequence[NetworkInterface]) -> List[str]:
    if not interfaces:
        return ["(none)"]
    lines: List[str] = []
    for interface in interfaces:
        state = "up" if interface.is_up else "down"
        if interface.is_running:
            state += ", running"
        lines.append(f"Name: {interface.name}")
        lines.append(f"  State: {state}")
        lines.append(f"  MAC: {_or_dash(interface.mac_address)}")
        lines.append(f"  MTU: {interface.mtu}")
        lines.append(f"  Speed: {interface.speed_mbps} Mbps")
        lines.append(f"  Duplex: {_or_dash(interface.duplex)}")
        lines.append(f"  Flags: {_or_dash(interface.flags)}")
        if interface.addresses:
            for address in interface.addresses:
                lines.append(f"  {_format_address(address)}")
        else:
            lines.append("  Addresses: -")
        lines.append("")
    lines.pop()
    return lines


def _render_connections(connections: Sequence[Connection]) -> List[str]:
    if not connections:
        return ["(none)"]
    rows = []
    for connection in connections:
        process = connection.process
        rows.append(
            [
                connection.protocol,
                str(connection.local),
                str(connection.remote) if connection.remote else "-",
                _or_dash(connection.state),
                str(process.pid) if process else "-",
                _or_dash(process.name) if process else "-",
            ]
        )
    return _table(["Protocol", "Local", "Remote", "State", "PID", "Process"], rows)


def _render_listening(sockets: Sequence[ListeningSocket]) -> List[str]:
    if not sockets:
        return ["(none)"]
    rows = []
    for socket in sockets:
        process = socket.process
        rows.append(
            [
                socket.protocol,
                str(socket.local),
                str(process.pid) if process else "-",
                _or_dash(process.name) if process else "-",
            ]
        )
    return _table(["Protocol", "Local", "PID", "Process"], rows)


def _render_routes(routes: Sequence[Route]) -> List[str]:
    if not routes:
        return ["(none)"]
    rows = [
        [
            route.destination,
            _or_dash(route.gateway),
            _or_dash(route.interface),
            str(route.metric) if route.metric is not None else "-",
            _or_dash(route.flags),
            route.family,
        ]
        for route in routes
    ]
    return _table(
        ["Destination", "Gateway", "Interface", "Metric", "Flags", "Family"], rows
    )


def _render_dns(dns: DnsConfig) -> List[str]:
    rows = [
        ["Servers", ", ".join(dns.servers) or "(none)"],
        ["Search domains", ", ".join(dns.search_domains) or "(none)"],
    ]
    return _table(["Field", "Value"], rows)


def _render_neighbors(neighbors: Sequence[Neighbor]) -> List[str]:
    if not neighbors:
        return ["(none)"]
    rows = [
        [
            neighbor.address,
            _or_dash(neighbor.mac_address),
            _or_dash(neighbor.interface),
            _or_dash(neighbor.state),
        ]
        for neighbor in neighbors
    ]
    return _table(["Address", "MAC", "Interface", "State"], rows)


def _render_wifi(links: Sequence[WifiLink]) -> List[str]:
    if not links:
        return ["(none)"]
    rows = [
        [
            _or_dash(link.interface),
            _or_dash(link.ssid),
            f"{link.signal_percent}%" if link.signal_percent is not None else "-",
            _or_dash(link.bssid),
        ]
        for link in links
    ]
    return _table(["Interface", "SSID", "Signal", "BSSID"], rows)


def _render_traffic(traffic: Sequence[TrafficCounters]) -> List[str]:
    if not traffic:
        return ["(none)"]
    rows = [
        [
            counter.interface,
            str(counter.bytes_received),
            str(counter.bytes_sent),
            str(counter.packets_received),
            str(counter.packets_sent),
            str(counter.errors_in),
            str(counter.errors_out),
            str(counter.drops_in),
            str(counter.drops_out),
        ]
        for counter in traffic
    ]
    return _table(
        [
            "Interface",
            "Received bytes",
            "Sent bytes",
            "Received packets",
            "Sent packets",
            "Errors in",
            "Errors out",
            "Drops in",
            "Drops out",
        ],
        rows,
    )


def _render_notes(notes: Sequence[CollectionNote]) -> List[str]:
    if not notes:
        return ["(none)"]
    return [f"- [{note.section}] {note.message}" for note in notes]


def render_txt_report(
    snapshot: NetworkSnapshot,
    notes: Sequence[CollectionNote] = (),
    app_version: str = __version__,
) -> str:
    """Render the complete snapshot as a plain-text report."""
    host = snapshot.host
    lines: List[str] = [
        f"Net Info {app_version} - Network Report",
        f"Generated: {host.captured_at.isoformat(sep=' ', timespec='seconds')}",
        f"Host: {host.hostname}",
        (f"OS: {host.os_name} {host.os_version}").rstrip(),
    ]
    sections = [
        ("Interfaces", _render_interfaces(snapshot.interfaces)),
        ("Connections", _render_connections(snapshot.connections)),
        ("Listening", _render_listening(snapshot.listening_sockets)),
        ("Routes", _render_routes(snapshot.routes)),
        ("DNS", _render_dns(snapshot.dns)),
        ("Neighbors", _render_neighbors(snapshot.neighbors)),
        ("Wi-Fi", _render_wifi(snapshot.wifi_links)),
        ("Traffic", _render_traffic(snapshot.traffic)),
        ("Notes", _render_notes(notes)),
    ]
    for title, body in sections:
        lines.append("")
        lines.extend(_section(title))
        lines.extend(body)
    return "\n".join(lines) + "\n"


def suggest_report_filename(hostname: str, moment: datetime) -> str:
    """Build a safe timestamped default report filename."""
    safe = re.sub(r"[^A-Za-z0-9._-]+", "-", hostname.strip()).strip("-") or "host"
    return f"net-info-{safe}-{moment.strftime('%Y%m%d-%H%M%S')}.txt"

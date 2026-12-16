"""Immutable domain models describing one network snapshot.

Nothing in this module touches psutil, Tkinter, sockets, or the filesystem.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Tuple


@dataclass(frozen=True)
class IpAddress:
    """An IPv4 or IPv6 address assigned to an interface."""

    address: str
    family: str
    netmask: str = ""
    broadcast: str = ""
    prefix_length: Optional[int] = None


@dataclass(frozen=True)
class NetworkInterface:
    """A network interface and its addresses."""

    name: str
    mac_address: str = ""
    mtu: int = 0
    is_up: bool = False
    is_running: bool = False
    speed_mbps: int = 0
    duplex: str = "unknown"
    flags: str = ""
    addresses: Tuple[IpAddress, ...] = ()

    @property
    def ipv4_addresses(self) -> Tuple[IpAddress, ...]:
        """IPv4 addresses assigned to the interface."""
        return tuple(a for a in self.addresses if a.family == "IPv4")

    @property
    def ipv6_addresses(self) -> Tuple[IpAddress, ...]:
        """IPv6 addresses assigned to the interface."""
        return tuple(a for a in self.addresses if a.family == "IPv6")


@dataclass(frozen=True)
class Route:
    """A routing table entry."""

    destination: str
    gateway: str = ""
    interface: str = ""
    metric: Optional[int] = None
    flags: str = ""
    family: str = "IPv4"


@dataclass(frozen=True)
class DnsConfig:
    """Configured DNS servers and search domains."""

    servers: Tuple[str, ...] = ()
    search_domains: Tuple[str, ...] = ()


@dataclass(frozen=True)
class TrafficCounters:
    """Per-interface traffic counters."""

    interface: str
    bytes_sent: int = 0
    bytes_received: int = 0
    packets_sent: int = 0
    packets_received: int = 0
    errors_in: int = 0
    errors_out: int = 0
    drops_in: int = 0
    drops_out: int = 0


@dataclass(frozen=True)
class ProcessRef:
    """The process owning a socket."""

    pid: int
    name: str = ""


@dataclass(frozen=True)
class SocketEndpoint:
    """An address and port pair."""

    address: str
    port: int

    def __str__(self) -> str:
        """Render IPv6 endpoints in brackets; an empty address means any."""
        host = self.address or "*"
        if ":" in host and not host.startswith("["):
            host = f"[{host}]"
        return f"{host}:{self.port}"


@dataclass(frozen=True)
class Connection:
    """An active network connection."""

    protocol: str
    local: SocketEndpoint
    remote: Optional[SocketEndpoint] = None
    state: str = ""
    process: Optional[ProcessRef] = None


@dataclass(frozen=True)
class ListeningSocket:
    """A socket waiting for incoming traffic."""

    protocol: str
    local: SocketEndpoint
    process: Optional[ProcessRef] = None


@dataclass(frozen=True)
class Neighbor:
    """An ARP/neighbour table entry."""

    address: str
    mac_address: str
    interface: str = ""
    state: str = ""


@dataclass(frozen=True)
class WifiLink:
    """The current Wi-Fi association, when the OS exposes it."""

    interface: str = ""
    ssid: str = ""
    signal_percent: Optional[int] = None
    bssid: str = ""


@dataclass(frozen=True)
class HostInfo:
    """Information about the machine that produced the snapshot."""

    hostname: str
    os_name: str
    os_version: str
    captured_at: datetime


@dataclass(frozen=True)
class CollectionNote:
    """A section that could not be fully collected and why."""

    section: str
    message: str


@dataclass(frozen=True)
class NetworkSnapshot:
    """A point-in-time picture of the machine's network state."""

    host: HostInfo
    interfaces: Tuple[NetworkInterface, ...] = ()
    routes: Tuple[Route, ...] = ()
    dns: DnsConfig = field(default_factory=DnsConfig)
    connections: Tuple[Connection, ...] = ()
    listening_sockets: Tuple[ListeningSocket, ...] = ()
    neighbors: Tuple[Neighbor, ...] = ()
    wifi_links: Tuple[WifiLink, ...] = ()
    traffic: Tuple[TrafficCounters, ...] = ()


@dataclass(frozen=True)
class CollectionResult:
    """A snapshot plus notes about partially failed sections."""

    snapshot: NetworkSnapshot
    notes: Tuple[CollectionNote, ...] = ()

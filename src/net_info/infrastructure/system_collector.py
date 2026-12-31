"""Collect a network snapshot from the host using psutil and OS adapters."""

from __future__ import annotations

import ipaddress
import platform
import socket
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple

import psutil

from ..domain.models import (
    CollectionNote,
    CollectionResult,
    Connection,
    DnsConfig,
    HostInfo,
    IpAddress,
    ListeningSocket,
    NetworkInterface,
    NetworkSnapshot,
    Neighbor,
    ProcessRef,
    Route,
    SocketEndpoint,
    TrafficCounters,
    WifiLink,
)
from .command_runner import CommandError, CommandRunner, SubprocessRunner
from .platform_adapters import (
    normalize_mac,
    parse_arp_an,
    parse_iw_dev,
    parse_iw_link,
    parse_macos_wifi_devices,
    parse_macos_wifi_network,
    parse_netstat_routes,
    parse_netsh_wifi,
    parse_nmcli_wifi,
    parse_proc_arp,
    parse_proc_ipv6_route,
    parse_proc_route,
    parse_resolv_conf,
    parse_scutil_dns,
    parse_windows_arp,
    parse_windows_dns,
    parse_windows_ipconfig_dns,
    parse_windows_neighbors,
    parse_windows_netstat_routes,
    parse_windows_routes,
)

WINDOWS_ROUTES_SCRIPT = (
    "Get-NetRoute | Select-Object DestinationPrefix,NextHop,InterfaceAlias,RouteMetric "
    "| ConvertTo-Json -Depth 3 -Compress"
)
WINDOWS_DNS_SCRIPT = (
    "$s = @(Get-DnsClientServerAddress | Select-Object InterfaceAlias,AddressFamily,"
    "ServerAddresses); "
    "$g = Get-DnsClientGlobalSetting | Select-Object -First 1 SuffixSearchList,Domain; "
    "[pscustomobject]@{ Servers = $s; Global = $g } | ConvertTo-Json -Depth 5 -Compress"
)
WINDOWS_NEIGHBORS_SCRIPT = (
    "Get-NetNeighbor | Where-Object { $_.LinkLayerAddress } | Select-Object IPAddress,"
    "LinkLayerAddress,InterfaceAlias,@{n='State';e={$_.State.ToString()}} "
    "| ConvertTo-Json -Depth 3 -Compress"
)
POWERSHELL_ARGS = ("powershell", "-NoProfile", "-NonInteractive", "-Command")
COMMAND_TIMEOUT_SECONDS = 10.0


def _host_info() -> HostInfo:
    return HostInfo(
        hostname=platform.node() or "unknown",
        os_name=platform.system() or "unknown",
        os_version=platform.release() or "",
        captured_at=datetime.now().astimezone(),
    )


def _ipv4_prefix(netmask: str) -> Optional[int]:
    if not netmask:
        return None
    try:
        return ipaddress.IPv4Network(f"0.0.0.0/{netmask}").prefixlen
    except ValueError:
        return None


def _ipv6_prefix(netmask: str) -> Optional[int]:
    if not netmask:
        return None
    try:
        return bin(int(ipaddress.IPv6Address(netmask))).count("1")
    except ValueError:
        return None


def _build_address(raw: Any) -> IpAddress:
    if raw.family == socket.AF_INET:
        return IpAddress(
            address=raw.address,
            family="IPv4",
            netmask=raw.netmask or "",
            broadcast=raw.broadcast or "",
            prefix_length=_ipv4_prefix(raw.netmask or ""),
        )
    return IpAddress(
        address=raw.address,
        family="IPv6",
        netmask=raw.netmask or "",
        broadcast=raw.broadcast or "",
        prefix_length=_ipv6_prefix(raw.netmask or ""),
    )


def _interface_duplex(psutil_module: Any, stats: Any) -> str:
    duplex_value = getattr(stats, "duplex", 0)
    full = getattr(psutil_module, "NIC_DUPLEX_FULL", 2)
    half = getattr(psutil_module, "NIC_DUPLEX_HALF", 1)
    if duplex_value == full:
        return "full"
    if duplex_value == half:
        return "half"
    return "unknown"


def _collect_interfaces(psutil_module: Any) -> Tuple[NetworkInterface, ...]:
    addrs_map = psutil_module.net_if_addrs()
    stats_map = psutil_module.net_if_stats()
    interfaces: List[NetworkInterface] = []
    for name in sorted(set(addrs_map) | set(stats_map)):
        stats = stats_map.get(name)
        mac_address = ""
        addresses: List[IpAddress] = []
        for raw in addrs_map.get(name, ()):  # type: ignore[union-attr]
            if raw.family not in (socket.AF_INET, socket.AF_INET6):
                candidate = normalize_mac(raw.address)
                if candidate and not mac_address:
                    mac_address = candidate
                continue
            address = _build_address(raw)
            addresses.append(address)
        flags = str(getattr(stats, "flags", "") or "") if stats is not None else ""
        flag_set = {part.strip() for part in flags.split(",") if part.strip()}
        is_up = bool(getattr(stats, "isup", False)) if stats is not None else False
        is_running = bool(is_up and ("running" in flag_set or not flag_set))
        interfaces.append(
            NetworkInterface(
                name=name,
                mac_address=mac_address,
                mtu=int(getattr(stats, "mtu", 0) or 0) if stats is not None else 0,
                is_up=is_up,
                is_running=is_running,
                speed_mbps=int(getattr(stats, "speed", 0) or 0)
                if stats is not None
                else 0,
                duplex=_interface_duplex(psutil_module, stats)
                if stats is not None
                else "unknown",
                flags=flags,
                addresses=tuple(addresses),
            )
        )
    return tuple(interfaces)


def _process_names(psutil_module: Any, pids: Iterable[int]) -> Dict[int, str]:
    names: Dict[int, str] = {}
    for pid in sorted(set(pids)):
        try:
            names[pid] = psutil_module.Process(pid).name() or ""
        except Exception:
            names[pid] = ""
    return names


def _socket_endpoint(value: Any) -> Optional[SocketEndpoint]:
    if not value:
        return None
    address = getattr(value, "ip", None)
    port = getattr(value, "port", None)
    if address is None or port is None:
        return None
    return SocketEndpoint(str(address), int(port))


def _protocol_for(socket_type: Any) -> Optional[str]:
    if socket_type == socket.SOCK_STREAM:
        return "TCP"
    if socket_type == socket.SOCK_DGRAM:
        return "UDP"
    return None


def _collect_sockets(psutil_module: Any) -> Tuple[Tuple[Connection, ...], Tuple[ListeningSocket, ...]]:
    raw_connections = psutil_module.net_connections(kind="inet")
    pids = [
        connection.pid
        for connection in raw_connections
        if getattr(connection, "pid", None) is not None
    ]
    names = _process_names(psutil_module, pids)
    connections: List[Connection] = []
    listening: List[ListeningSocket] = []
    listen_state = getattr(psutil_module, "CONN_LISTEN", "LISTEN")

    for raw in raw_connections:
        protocol = _protocol_for(raw.type)
        local = _socket_endpoint(raw.laddr)
        if protocol is None or local is None:
            continue
        pid = getattr(raw, "pid", None)
        process = ProcessRef(pid=pid, name=names.get(pid, "")) if pid is not None else None
        remote = _socket_endpoint(raw.raddr)
        state = str(getattr(raw, "status", "") or "")
        if protocol == "TCP" and state == listen_state:
            listening.append(
                ListeningSocket(protocol=protocol, local=local, process=process)
            )
        elif protocol == "UDP" and remote is None:
            if local.port > 0:
                listening.append(
                    ListeningSocket(protocol=protocol, local=local, process=process)
                )
        else:
            connections.append(
                Connection(
                    protocol=protocol,
                    local=local,
                    remote=remote,
                    state=state,
                    process=process,
                )
            )

    connections.sort(
        key=lambda item: (
            item.protocol,
            item.local.address,
            item.local.port,
            item.remote.address if item.remote else "",
            item.remote.port if item.remote else 0,
            item.state,
            item.process.pid if item.process else -1,
        )
    )
    listening.sort(
        key=lambda item: (
            item.protocol,
            item.local.address,
            item.local.port,
            item.process.pid if item.process else -1,
        )
    )
    return tuple(connections), tuple(listening)


def _collect_traffic(psutil_module: Any) -> Tuple[TrafficCounters, ...]:
    counters = psutil_module.net_io_counters(pernic=True) or {}
    result: List[TrafficCounters] = []
    for name in sorted(counters):
        counter = counters[name]
        result.append(
            TrafficCounters(
                interface=name,
                bytes_sent=int(counter.bytes_sent),
                bytes_received=int(counter.bytes_recv),
                packets_sent=int(counter.packets_sent),
                packets_received=int(counter.packets_recv),
                errors_in=int(counter.errin),
                errors_out=int(counter.errout),
                drops_in=int(counter.dropin),
                drops_out=int(counter.dropout),
            )
        )
    return tuple(result)


def _with_fallback(
    primary: Callable[[], Any], fallback: Callable[[], Any]
) -> Any:
    """Try the preferred command, then a legacy fallback on failure."""
    try:
        return primary()
    except (CommandError, ValueError) as primary_error:
        try:
            return fallback()
        except Exception as fallback_error:
            primary_message = str(primary_error) or primary_error.__class__.__name__
            fallback_message = str(fallback_error) or fallback_error.__class__.__name__
            raise CommandError(
                f"{primary_message}; fallback failed: {fallback_message}"
            ) from fallback_error


def _collect_routes(
    platform_name: str, runner: CommandRunner, proc_root: Path
) -> Tuple[Route, ...]:
    if platform_name.startswith("win"):
        def primary() -> Tuple[Route, ...]:
            output = runner.run(
                [*POWERSHELL_ARGS, WINDOWS_ROUTES_SCRIPT],
                timeout=COMMAND_TIMEOUT_SECONDS,
            )
            return parse_windows_routes(output)

        def fallback() -> Tuple[Route, ...]:
            output = runner.run(["netstat", "-rn"], timeout=COMMAND_TIMEOUT_SECONDS)
            return parse_windows_netstat_routes(output)

        return _with_fallback(primary, fallback)
    if platform_name == "darwin":
        ipv4 = runner.run(["netstat", "-rn", "-f", "inet"])
        ipv6 = runner.run(["netstat", "-rn", "-f", "inet6"])
        return parse_netstat_routes(ipv4, "IPv4") + parse_netstat_routes(ipv6, "IPv6")
    routes: List[Route] = []
    ipv4_path = proc_root / "net" / "route"
    ipv6_path = proc_root / "net" / "ipv6_route"
    if ipv4_path.exists():
        routes.extend(parse_proc_route(ipv4_path.read_text(encoding="utf-8")))
    if ipv6_path.exists():
        routes.extend(parse_proc_ipv6_route(ipv6_path.read_text(encoding="utf-8")))
    return tuple(routes)


def _collect_dns(
    platform_name: str, runner: CommandRunner, resolv_conf: Path
) -> DnsConfig:
    if platform_name.startswith("win"):
        def primary() -> DnsConfig:
            output = runner.run(
                [*POWERSHELL_ARGS, WINDOWS_DNS_SCRIPT],
                timeout=COMMAND_TIMEOUT_SECONDS,
            )
            return parse_windows_dns(output)

        def fallback() -> DnsConfig:
            output = runner.run(["ipconfig", "/all"], timeout=COMMAND_TIMEOUT_SECONDS)
            return parse_windows_ipconfig_dns(output)

        return _with_fallback(primary, fallback)
    if platform_name == "darwin":
        return parse_scutil_dns(runner.run(["scutil", "--dns"]))
    if resolv_conf.exists():
        return parse_resolv_conf(resolv_conf.read_text(encoding="utf-8"))
    return DnsConfig()


def _collect_neighbors(
    platform_name: str, runner: CommandRunner, proc_root: Path
) -> Tuple[Neighbor, ...]:
    if platform_name.startswith("win"):
        def primary() -> Tuple[Neighbor, ...]:
            output = runner.run(
                [*POWERSHELL_ARGS, WINDOWS_NEIGHBORS_SCRIPT],
                timeout=COMMAND_TIMEOUT_SECONDS,
            )
            return parse_windows_neighbors(output)

        def fallback() -> Tuple[Neighbor, ...]:
            output = runner.run(["arp", "-a"], timeout=COMMAND_TIMEOUT_SECONDS)
            return parse_windows_arp(output)

        return _with_fallback(primary, fallback)
    if platform_name == "darwin":
        return parse_arp_an(runner.run(["arp", "-an"]))
    arp_path = proc_root / "net" / "arp"
    if arp_path.exists():
        return parse_proc_arp(arp_path.read_text(encoding="utf-8"))
    return ()


def _collect_wifi(platform_name: str, runner: CommandRunner) -> Tuple[WifiLink, ...]:
    try:
        if platform_name.startswith("win"):
            return parse_netsh_wifi(
                runner.run(["netsh", "wlan", "show", "interfaces"])
            )
        if platform_name == "darwin":
            ports = runner.run(["networksetup", "-listallhardwareports"])
            links: List[WifiLink] = []
            for device in parse_macos_wifi_devices(ports):
                try:
                    output = runner.run(["networksetup", "-getairportnetwork", device])
                except CommandError:
                    continue
                link = parse_macos_wifi_network(output, device)
                if link is not None:
                    links.append(link)
            return tuple(links)
        try:
            interfaces = parse_iw_dev(runner.run(["iw", "dev"]))
        except CommandError:
            interfaces = ()
        if interfaces:
            links = []
            for interface in interfaces:
                try:
                    output = runner.run(["iw", "dev", interface, "link"])
                except CommandError:
                    continue
                link = parse_iw_link(output, interface)
                if link is not None:
                    links.append(link)
            return tuple(links)
        return parse_nmcli_wifi(
            runner.run(["nmcli", "-t", "-f", "IN-USE,SSID,SIGNAL", "dev", "wifi"])
        )
    except Exception:
        return ()


def _safe_section(
    name: str,
    action: Callable[[], Any],
    default: Any,
    notes: List[CollectionNote],
) -> Any:
    try:
        return action()
    except Exception as exc:
        notes.append(CollectionNote(section=name, message=str(exc) or exc.__class__.__name__))
        return default


class SystemNetworkCollector:
    """Default collector combining psutil with platform adapters."""

    def __init__(
        self,
        runner: Optional[CommandRunner] = None,
        platform_name: Optional[str] = None,
        proc_root: Path = Path("/proc"),
        resolv_conf: Path = Path("/etc/resolv.conf"),
        psutil_module: Optional[Any] = None,
        host_provider: Optional[Callable[[], HostInfo]] = None,
    ) -> None:
        self._runner = runner if runner is not None else SubprocessRunner()
        self._platform = platform.system() if platform_name is None else platform_name
        self._proc_root = Path(proc_root)
        self._resolv_conf = Path(resolv_conf)
        self._psutil = psutil if psutil_module is None else psutil_module
        self._host_provider = _host_info if host_provider is None else host_provider

    def collect(self) -> CollectionResult:
        """Collect every section, recording notes for failed sections."""
        notes: List[CollectionNote] = []
        host = self._host_provider()
        interfaces = _safe_section(
            "Interfaces",
            lambda: _collect_interfaces(self._psutil),
            (),
            notes,
        )
        routes = _safe_section(
            "Routes",
            lambda: _collect_routes(self._platform, self._runner, self._proc_root),
            (),
            notes,
        )
        dns = _safe_section(
            "DNS",
            lambda: _collect_dns(self._platform, self._runner, self._resolv_conf),
            DnsConfig(),
            notes,
        )
        try:
            connections, listening = _collect_sockets(self._psutil)
        except Exception as exc:
            notes.append(
                CollectionNote(
                    section="Connections",
                    message=str(exc) or exc.__class__.__name__,
                )
            )
            connections, listening = (), ()
        neighbors = _safe_section(
            "Neighbors",
            lambda: _collect_neighbors(self._platform, self._runner, self._proc_root),
            (),
            notes,
        )
        traffic = _safe_section(
            "Traffic",
            lambda: _collect_traffic(self._psutil),
            (),
            notes,
        )
        wifi = _collect_wifi(self._platform, self._runner)
        snapshot = NetworkSnapshot(
            host=host,
            interfaces=interfaces,
            routes=routes,
            dns=dns,
            connections=connections,
            listening_sockets=listening,
            neighbors=neighbors,
            wifi_links=wifi,
            traffic=traffic,
        )
        return CollectionResult(snapshot=snapshot, notes=tuple(notes))

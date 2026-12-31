"""Pure parsers for platform-specific network command and file output."""

from __future__ import annotations

import ipaddress
import json
import re
import string
from typing import Any, Dict, List, Optional, Tuple

from ..domain.models import DnsConfig, Neighbor, Route, WifiLink

_IW_SSID_RE = re.compile(r"^\s*SSID:\s*(.*?)\s*$")
_IW_BSSID_RE = re.compile(r"^\s*Connected to\s+([0-9a-fA-F:]+)")
_IW_SIGNAL_RE = re.compile(r"^\s*signal:\s*(-?\d+)\s*dBm")
_ARP_AN_RE = re.compile(r"\(([^)]+)\)\s+at\s+(\S+)\s+on\s+(\S+)")
_SCUTIL_NAMESERVER_RE = re.compile(r"^\s*nameserver\[\d+\]\s*:\s*(\S+)")
_SCUTIL_SEARCH_RE = re.compile(r"^\s*search domain\[\d+\]\s*:\s*(.+?)\s*$")
_CURRENT_WIFI_RE = re.compile(r"^\s*Current Wi-Fi Network:\s*(.+?)\s*$")
_NETSH_PERCENT_RE = re.compile(r"(\d+)\s*%")


def normalize_mac(value: str) -> str:
    """Return a lower-case colon MAC address, or an empty string if invalid."""
    text = (value or "").strip()
    if not text or text == "(incomplete)":
        return ""
    parts = re.split(r"[:-]", text)
    if len(parts) != 6:
        return ""
    for part in parts:
        if not part or len(part) > 2 or any(ch not in string.hexdigits for ch in part):
            return ""
    return ":".join(f"{int(part, 16):02x}" for part in parts)


def _unique(items: List[str]) -> Tuple[str, ...]:
    return tuple(dict.fromkeys(item for item in items if item))


def _as_list(value: Any) -> List[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [value]


def _hex_ipv4_le(value: str) -> str:
    raw = bytes.fromhex(value)
    if len(raw) != 4:
        raise ValueError(f"invalid IPv4 hex value: {value!r}")
    return ".".join(str(byte) for byte in reversed(raw))


def _ipv6_from_hex(value: str) -> str:
    raw = bytes.fromhex(value)
    if len(raw) != 16:
        raise ValueError(f"invalid IPv6 hex value: {value!r}")
    return str(ipaddress.IPv6Address(raw))


def parse_proc_route(text: str) -> Tuple[Route, ...]:
    """Parse Linux ``/proc/net/route`` (IPv4 routes)."""
    routes: List[Route] = []
    for line in text.splitlines()[1:]:
        fields = line.split()
        if len(fields) < 8:
            continue
        try:
            destination = _hex_ipv4_le(fields[1])
            gateway = _hex_ipv4_le(fields[2])
            mask = _hex_ipv4_le(fields[7])
            prefix = ipaddress.IPv4Network(f"0.0.0.0/{mask}").prefixlen
        except ValueError:
            continue
        destination_text = "default" if prefix == 0 else f"{destination}/{prefix}"
        gateway_text = "" if gateway == "0.0.0.0" else gateway
        metric = int(fields[6]) if fields[6].isdigit() else None
        routes.append(
            Route(
                destination=destination_text,
                gateway=gateway_text,
                interface=fields[0],
                metric=metric,
                flags=fields[3],
                family="IPv4",
            )
        )
    return tuple(routes)


def parse_proc_ipv6_route(text: str) -> Tuple[Route, ...]:
    """Parse Linux ``/proc/net/ipv6_route``."""
    routes: List[Route] = []
    for line in text.splitlines():
        fields = line.split()
        if len(fields) < 10:
            continue
        try:
            prefix = int(fields[1], 16)
            destination = _ipv6_from_hex(fields[0])
            gateway = _ipv6_from_hex(fields[4])
            metric = int(fields[5], 16)
        except ValueError:
            continue
        destination_text = "default" if prefix == 0 else f"{destination}/{prefix}"
        gateway_text = "" if gateway == "::" else gateway
        routes.append(
            Route(
                destination=destination_text,
                gateway=gateway_text,
                interface=fields[9],
                metric=metric,
                flags=fields[8],
                family="IPv6",
            )
        )
    return tuple(routes)


def parse_proc_arp(text: str) -> Tuple[Neighbor, ...]:
    """Parse Linux ``/proc/net/arp``."""
    neighbors: List[Neighbor] = []
    for line in text.splitlines()[1:]:
        fields = line.split()
        if len(fields) < 6:
            continue
        try:
            flags = int(fields[2], 16)
        except ValueError:
            continue
        mac = normalize_mac(fields[3])
        if not (flags & 0x2) or not mac:
            continue
        neighbors.append(
            Neighbor(
                address=fields[0],
                mac_address=mac,
                interface=fields[5],
                state="complete",
            )
        )
    return tuple(neighbors)


def parse_resolv_conf(text: str) -> DnsConfig:
    """Parse ``/etc/resolv.conf`` directives."""
    servers: List[str] = []
    search: List[str] = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith(("#", ";")):
            continue
        fields = line.split()
        directive = fields[0]
        if directive == "nameserver" and len(fields) >= 2:
            servers.append(fields[1])
        elif directive == "search":
            search.extend(fields[1:])
        elif directive == "domain" and len(fields) >= 2:
            search.append(fields[1])
    return DnsConfig(
        servers=_unique(servers),
        search_domains=_unique([domain for domain in search if domain != "."]),
    )


def parse_netstat_routes(text: str, family: str = "IPv4") -> Tuple[Route, ...]:
    """Parse macOS ``netstat -rn`` output."""
    routes: List[Route] = []
    for raw_line in text.splitlines():
        fields = raw_line.split()
        if len(fields) < 4 or fields[0] == "Destination":
            continue
        destination, gateway, flags, interface = fields[:4]
        gateway = gateway.split("%", 1)[0]
        routes.append(
            Route(
                destination=destination,
                gateway=gateway,
                interface=interface,
                metric=None,
                flags=flags,
                family=family,
            )
        )
    return tuple(routes)


def parse_arp_an(text: str) -> Tuple[Neighbor, ...]:
    """Parse macOS ``arp -an`` output."""
    neighbors: List[Neighbor] = []
    for match in _ARP_AN_RE.finditer(text):
        address, raw_mac, interface = match.groups()
        mac = normalize_mac(raw_mac)
        if not mac:
            continue
        neighbors.append(
            Neighbor(address=address, mac_address=mac, interface=interface, state="")
        )
    return tuple(neighbors)


def parse_scutil_dns(text: str) -> DnsConfig:
    """Parse macOS ``scutil --dns`` output."""
    servers: List[str] = []
    search: List[str] = []
    for line in text.splitlines():
        server_match = _SCUTIL_NAMESERVER_RE.match(line)
        if server_match:
            servers.append(server_match.group(1))
        search_match = _SCUTIL_SEARCH_RE.match(line)
        if search_match:
            search.append(search_match.group(1))
    return DnsConfig(servers=_unique(servers), search_domains=_unique(search))


def parse_macos_wifi_devices(text: str) -> Tuple[str, ...]:
    """Return Wi-Fi device names from ``networksetup -listallhardwareports``."""
    blocks = text.split("\n\n")
    devices: List[str] = []
    for block in blocks:
        port = ""
        device = ""
        for line in block.splitlines():
            key, _, value = line.partition(":")
            key = key.strip()
            value = value.strip()
            if key == "Hardware Port":
                port = value
            elif key == "Device":
                device = value
        if device and port.lower() in ("wi-fi", "airport"):
            devices.append(device)
    return tuple(dict.fromkeys(devices))


def parse_macos_wifi_network(text: str, interface: str) -> Optional[WifiLink]:
    """Parse ``networksetup -getairportnetwork <device>`` output."""
    for line in text.splitlines():
        match = _CURRENT_WIFI_RE.match(line)
        if match:
            ssid = match.group(1).strip()
            if ssid:
                return WifiLink(interface=interface, ssid=ssid)
    return None


def dbm_to_percent(dbm: int) -> int:
    """Convert a Wi-Fi signal in dBm to a clamped 0-100 percentage."""
    return max(0, min(100, 2 * (dbm + 100)))


def parse_iw_dev(text: str) -> Tuple[str, ...]:
    """Return managed wireless interface names from ``iw dev``."""
    interfaces: List[str] = []
    pending: Optional[str] = None
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if line.startswith("Interface "):
            pending = line.split(None, 1)[1].strip()
        elif line.startswith("type ") and pending is not None:
            if line.split(None, 1)[1].strip() == "managed":
                interfaces.append(pending)
            pending = None
    return tuple(dict.fromkeys(interfaces))


def parse_iw_link(text: str, interface: str) -> Optional[WifiLink]:
    """Parse ``iw dev <interface> link`` output."""
    if "Not connected" in text:
        return None
    ssid: Optional[str] = None
    bssid = ""
    signal: Optional[int] = None
    for line in text.splitlines():
        ssid_match = _IW_SSID_RE.match(line)
        if ssid_match:
            ssid = ssid_match.group(1)
        bssid_match = _IW_BSSID_RE.match(line)
        if bssid_match:
            bssid = bssid_match.group(1).lower()
        signal_match = _IW_SIGNAL_RE.match(line)
        if signal_match:
            signal = dbm_to_percent(int(signal_match.group(1)))
    if ssid is None:
        return None
    return WifiLink(
        interface=interface, ssid=ssid, signal_percent=signal, bssid=bssid
    )


def _split_nmcli(line: str) -> List[str]:
    fields: List[str] = []
    current: List[str] = []
    escaped = False
    for char in line:
        if escaped:
            current.append(char)
            escaped = False
        elif char == "\\":
            escaped = True
        elif char == ":":
            fields.append("".join(current))
            current = []
        else:
            current.append(char)
    if escaped:
        current.append("\\")
    fields.append("".join(current))
    return fields


def parse_nmcli_wifi(text: str) -> Tuple[WifiLink, ...]:
    """Parse active Wi-Fi entries from ``nmcli -t -f IN-USE,SSID,SIGNAL dev wifi``."""
    links: List[WifiLink] = []
    for line in text.splitlines():
        fields = _split_nmcli(line)
        if len(fields) < 3:
            continue
        in_use, ssid, raw_signal = fields[0].strip(), fields[1], fields[2].strip()
        if in_use != "*" or not ssid:
            continue
        signal = int(raw_signal) if raw_signal.isdigit() else None
        links.append(WifiLink(interface="", ssid=ssid, signal_percent=signal))
    return tuple(links)


def _json_items(text: str) -> List[Dict[str, Any]]:
    payload = json.loads(text)
    if isinstance(payload, dict):
        return [payload]
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    return []


def parse_windows_routes(text: str) -> Tuple[Route, ...]:
    """Parse PowerShell ``Get-NetRoute`` JSON output."""
    routes: List[Route] = []
    for item in _json_items(text):
        raw_destination = item.get("DestinationPrefix")
        if not isinstance(raw_destination, str) or not raw_destination:
            continue
        family = "IPv6" if ":" in raw_destination else "IPv4"
        if raw_destination in ("0.0.0.0/0", "::/0"):
            destination = "default"
        else:
            destination = raw_destination
        gateway = item.get("NextHop")
        gateway_text = (
            gateway.strip()
            if isinstance(gateway, str) and gateway.strip() not in ("", "0.0.0.0", "::")
            else ""
        )
        interface = item.get("InterfaceAlias")
        interface_text = interface.strip() if isinstance(interface, str) else ""
        metric_raw = item.get("RouteMetric")
        try:
            metric = int(metric_raw) if metric_raw is not None else None
        except (TypeError, ValueError):
            metric = None
        routes.append(
            Route(
                destination=destination,
                gateway=gateway_text,
                interface=interface_text,
                metric=metric,
                flags="",
                family=family,
            )
        )
    return tuple(routes)


def parse_windows_dns(text: str) -> DnsConfig:
    """Parse the combined PowerShell DNS JSON payload."""
    try:
        payload = json.loads(text)
    except (TypeError, ValueError):
        return DnsConfig()
    if not isinstance(payload, dict):
        return DnsConfig()
    servers: List[str] = []
    for item in _as_list(payload.get("Servers")):
        if not isinstance(item, dict):
            continue
        for address in _as_list(item.get("ServerAddresses")):
            if isinstance(address, str) and address.strip():
                servers.append(address.strip())
    search: List[str] = []
    global_settings = payload.get("Global")
    if isinstance(global_settings, dict):
        for domain in _as_list(global_settings.get("SuffixSearchList")):
            if isinstance(domain, str) and domain.strip():
                search.append(domain.strip())
        domain = global_settings.get("Domain")
        if isinstance(domain, str) and domain.strip():
            search.append(domain.strip())
    return DnsConfig(servers=_unique(servers), search_domains=_unique(search))


def parse_windows_neighbors(text: str) -> Tuple[Neighbor, ...]:
    """Parse PowerShell ``Get-NetNeighbor`` JSON output."""
    neighbors: List[Neighbor] = []
    for item in _json_items(text):
        address = item.get("IPAddress")
        mac = normalize_mac(str(item.get("LinkLayerAddress") or ""))
        if not isinstance(address, str) or not address or not mac:
            continue
        interface = item.get("InterfaceAlias")
        state = item.get("State")
        neighbors.append(
            Neighbor(
                address=address,
                mac_address=mac,
                interface=interface.strip() if isinstance(interface, str) else "",
                state=state.strip() if isinstance(state, str) else "",
            )
        )
    return tuple(neighbors)


def _is_ip_address(value: str) -> bool:
    """Return whether ``value`` is an IPv4/IPv6 address, ignoring a zone id."""
    try:
        ipaddress.ip_address(value.split("%", 1)[0])
    except ValueError:
        return False
    return True


def parse_windows_netstat_routes(text: str) -> Tuple[Route, ...]:
    """Parse Windows ``netstat -rn`` IPv4 and IPv6 route tables."""
    routes: List[Route] = []
    for raw_line in text.splitlines():
        fields = raw_line.split()
        if len(fields) < 4:
            continue
        if _is_ip_address(fields[0]) and _is_ip_address(fields[1]):
            try:
                network = ipaddress.IPv4Network(f"{fields[0]}/{fields[1]}", strict=False)
            except ValueError:
                continue
            destination = "default" if network.prefixlen == 0 else str(network)
            gateway = (
                fields[2]
                if _is_ip_address(fields[2]) and fields[2] != "0.0.0.0"
                else ""
            )
            metric = int(fields[4]) if len(fields) >= 5 and fields[4].isdigit() else None
            routes.append(
                Route(
                    destination=destination,
                    gateway=gateway,
                    interface=fields[3],
                    metric=metric,
                    flags="",
                    family="IPv4",
                )
            )
            continue
        if fields[0].isdigit() and fields[1].isdigit() and ":" in fields[2]:
            destination = "default" if fields[2] == "::/0" else fields[2]
            gateway = ""
            if _is_ip_address(fields[3]) and fields[3] != "::":
                gateway = fields[3].split("%", 1)[0]
            routes.append(
                Route(
                    destination=destination,
                    gateway=gateway,
                    interface=fields[0],
                    metric=int(fields[1]),
                    flags="",
                    family="IPv6",
                )
            )
    return tuple(routes)


_IPCONFIG_IGNORED_DNS_KEYS = ("enabled", "wins", "registration")
_IPCONFIG_BOOLEAN_VALUES = {"yes", "no", "true", "false", "да", "нет"}


def parse_windows_ipconfig_dns(text: str) -> DnsConfig:
    """Parse DNS servers and suffixes from Windows ``ipconfig /all`` output."""
    servers: List[str] = []
    search: List[str] = []
    in_servers = False
    for raw_line in text.splitlines():
        stripped = raw_line.strip()
        if not stripped:
            in_servers = False
            continue
        tokens = stripped.split()
        if in_servers and all(_is_ip_address(token) for token in tokens):
            servers.extend(tokens)
            continue
        key, separator, value = raw_line.partition(":")
        if not separator:
            in_servers = False
            continue
        normalized_key = key.rstrip(" .").strip().lower()
        clean_value = value.strip()
        if "dns" not in normalized_key:
            in_servers = False
            continue
        value_tokens = clean_value.split()
        if value_tokens and all(_is_ip_address(token) for token in value_tokens):
            servers.extend(value_tokens)
            in_servers = True
            continue
        in_servers = False
        if any(ignored in normalized_key for ignored in _IPCONFIG_IGNORED_DNS_KEYS):
            continue
        if not clean_value or clean_value.lower() in _IPCONFIG_BOOLEAN_VALUES:
            continue
        for item in clean_value.replace(",", " ").split():
            search.append(item)
    return DnsConfig(servers=_unique(servers), search_domains=_unique(search))


def parse_windows_arp(text: str) -> Tuple[Neighbor, ...]:
    """Parse Windows ``arp -a`` output with interface sections."""
    neighbors: List[Neighbor] = []
    interface = ""
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if "---" in line and ":" in line:
            interface = line.partition(":")[2].split("---", 1)[0].strip()
            continue
        fields = line.split()
        if len(fields) < 2 or not _is_ip_address(fields[0]):
            continue
        mac = normalize_mac(fields[1])
        if not mac:
            continue
        state = fields[2].lower() if len(fields) >= 3 else ""
        if state in ("dynamic", "динамический"):
            state = "dynamic"
        elif state in ("static", "статический"):
            state = "static"
        neighbors.append(
            Neighbor(
                address=fields[0],
                mac_address=mac,
                interface=interface,
                state=state,
            )
        )
    return tuple(neighbors)


_NETSH_NAME_KEYS = {"name", "имя"}
_NETSH_STATE_KEYS = {"state", "состояние"}
_NETSH_SSID_KEYS = {"ssid", "имя ssid"}
_NETSH_BSSID_KEYS = {"ap bssid", "bssid"}
_NETSH_SIGNAL_KEYS = {"signal", "сигнал"}
_NETSH_INTERFACE_KEYS = {"interface name", "имя интерфейса"}


def parse_netsh_wifi(text: str) -> Tuple[WifiLink, ...]:
    """Parse ``netsh wlan show interfaces`` output (English and Russian labels)."""
    links: List[WifiLink] = []
    current: Dict[str, Any] = {}
    pending_interface = ""

    def flush() -> None:
        ssid = str(current.get("ssid") or "")
        if not ssid:
            return
        state = str(current.get("state") or "").lower()
        if state and state not in ("connected", "подключено"):
            return
        links.append(
            WifiLink(
                interface=str(current.get("name") or pending_interface),
                ssid=ssid,
                signal_percent=current.get("signal"),
                bssid=str(current.get("bssid") or ""),
            )
        )

    for raw_line in text.splitlines():
        key, separator, value = raw_line.partition(":")
        if not separator:
            continue
        normalized_key = " ".join(key.strip().lower().split())
        clean_value = value.strip()
        if normalized_key in _NETSH_INTERFACE_KEYS:
            pending_interface = clean_value
            continue
        if normalized_key in _NETSH_NAME_KEYS:
            if current.get("name"):
                flush()
                current = {}
            current["name"] = clean_value
        elif normalized_key in _NETSH_STATE_KEYS:
            current["state"] = clean_value
        elif normalized_key in _NETSH_SSID_KEYS:
            current["ssid"] = clean_value
        elif normalized_key in _NETSH_BSSID_KEYS:
            current["bssid"] = clean_value
        elif normalized_key in _NETSH_SIGNAL_KEYS:
            match = _NETSH_PERCENT_RE.search(clean_value)
            current["signal"] = int(match.group(1)) if match else None
    flush()
    return tuple(links)

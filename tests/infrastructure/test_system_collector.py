import json
import platform
import socket
from pathlib import Path
from types import SimpleNamespace

import psutil
import pytest

from net_info.domain.models import DnsConfig, HostInfo, Route, WifiLink
from net_info.infrastructure import system_collector as sc
from net_info.infrastructure.command_runner import CommandError, SubprocessRunner


def make_addr(family, address, netmask=None, broadcast=None):
    return SimpleNamespace(
        family=family,
        address=address,
        netmask=netmask,
        broadcast=broadcast,
        ptp=None,
    )


def make_stats(isup=True, duplex=0, speed=0, mtu=1500, flags=""):
    return SimpleNamespace(
        isup=isup, duplex=duplex, speed=speed, mtu=mtu, flags=flags
    )


class FakeProcess:
    def __init__(self, name_value=None, error=None):
        self._name_value = name_value
        self._error = error

    def name(self):
        if self._error is not None:
            raise self._error
        return self._name_value


class FakePsutil:
    CONN_LISTEN = "LISTEN"
    NIC_DUPLEX_FULL = 2
    NIC_DUPLEX_HALF = 1

    def __init__(
        self,
        addrs=None,
        stats=None,
        connections=None,
        io=None,
        processes=None,
        errors=None,
    ):
        self.addrs = {} if addrs is None else addrs
        self.stats = {} if stats is None else stats
        self.connections = [] if connections is None else connections
        self.io = {} if io is None else io
        self.processes = {} if processes is None else processes
        self.errors = {} if errors is None else errors

    def _maybe_raise(self, method):
        error = self.errors.get(method)
        if error is not None:
            raise error

    def net_if_addrs(self):
        self._maybe_raise("net_if_addrs")
        return self.addrs

    def net_if_stats(self):
        self._maybe_raise("net_if_stats")
        return self.stats

    def net_connections(self, kind="inet"):
        self._maybe_raise("net_connections")
        return self.connections

    def net_io_counters(self, pernic=True):
        self._maybe_raise("net_io_counters")
        return self.io

    def Process(self, pid):
        value = self.processes.get(pid)
        if isinstance(value, Exception):
            return FakeProcess(error=value)
        return FakeProcess(name_value=value)


class FakeRunner:
    def __init__(self, handler):
        self.handler = handler
        self.calls = []

    def run(self, args, timeout=5.0):
        call_args = list(args)
        self.calls.append((call_args, timeout))
        return self.handler(call_args)


def make_conn(
    socket_type=socket.SOCK_STREAM,
    laddr=None,
    raddr=(),
    status="ESTABLISHED",
    pid=None,
    include_pid=True,
):
    kwargs = dict(
        fd=1,
        family=socket.AF_INET,
        type=socket_type,
        laddr=laddr,
        raddr=raddr,
        status=status,
    )
    if include_pid:
        kwargs["pid"] = pid
    return SimpleNamespace(**kwargs)


def endpoint(ip, port):
    return SimpleNamespace(ip=ip, port=port)


def test_host_info_uses_platform_values(monkeypatch):
    monkeypatch.setattr(platform, "node", lambda: "")
    monkeypatch.setattr(platform, "system", lambda: "")
    monkeypatch.setattr(platform, "release", lambda: "")
    info = sc._host_info()
    assert info.hostname == "unknown"
    assert info.os_name == "unknown"
    assert info.os_version == ""
    assert info.captured_at.tzinfo is not None

    monkeypatch.setattr(platform, "node", lambda: "box")
    monkeypatch.setattr(platform, "system", lambda: "Linux")
    monkeypatch.setattr(platform, "release", lambda: "6.8")
    info = sc._host_info()
    assert (info.hostname, info.os_name, info.os_version) == ("box", "Linux", "6.8")


def test_prefix_helpers():
    assert sc._ipv4_prefix("255.255.255.0") == 24
    assert sc._ipv4_prefix("") is None
    assert sc._ipv4_prefix("not-a-mask") is None
    assert sc._ipv6_prefix("ffff:ffff:ffff:ffff::") == 64
    assert sc._ipv6_prefix("") is None
    assert sc._ipv6_prefix("bad") is None


def test_collect_interfaces_branches():
    fake = FakePsutil(
        addrs={
            "eth0": [
                make_addr(socket.AF_INET, "192.168.1.10", "255.255.255.0", "192.168.1.255"),
                make_addr(socket.AF_INET6, "fe80::1", "ffff:ffff:ffff:ffff::"),
                make_addr(17, "AA-BB-CC-DD-EE-FF"),
                make_addr(17, "00:11:22:33:44:55"),
                make_addr(17, "not-a-mac"),
            ],
            "lo": [
                make_addr(socket.AF_INET, "127.0.0.1", ""),
                make_addr(socket.AF_INET6, "::1", "bad"),
            ],
            "stats-only": [],
            "half": [],
            "down": [],
        },
        stats={
            "eth0": make_stats(True, 2, 1000, 1500, "up,running"),
            "stats-only": make_stats(True, 0, 0, 0, "up,broadcast"),
            "half": make_stats(True, 1, 0, 1500, ""),
            "down": make_stats(False, 0, 0, 1500, "up,running"),
        },
    )
    interfaces = {item.name: item for item in sc._collect_interfaces(fake)}
    assert list(interfaces) == ["down", "eth0", "half", "lo", "stats-only"]

    eth0 = interfaces["eth0"]
    assert eth0.mac_address == "aa:bb:cc:dd:ee:ff"
    assert eth0.is_up and eth0.is_running
    assert eth0.speed_mbps == 1000
    assert eth0.duplex == "full"
    assert len(eth0.addresses) == 2
    assert eth0.addresses[0].prefix_length == 24
    assert eth0.addresses[0].broadcast == "192.168.1.255"
    assert eth0.addresses[1].prefix_length == 64
    assert eth0.addresses[1].broadcast == ""

    lo = interfaces["lo"]
    assert lo.mac_address == ""
    assert lo.mtu == 0
    assert not lo.is_up and not lo.is_running
    assert lo.duplex == "unknown"
    assert lo.flags == ""
    assert lo.addresses[0].prefix_length is None
    assert lo.addresses[1].prefix_length is None

    stats_only = interfaces["stats-only"]
    assert stats_only.addresses == ()
    assert stats_only.is_up and not stats_only.is_running
    assert stats_only.duplex == "unknown"

    half = interfaces["half"]
    assert half.is_running
    assert half.duplex == "half"

    down = interfaces["down"]
    assert not down.is_up and not down.is_running
    assert down.flags == "up,running"
    assert down.duplex == "unknown"


def test_collect_traffic_handles_none_and_sorts():
    fake_none = FakePsutil(io=None)
    fake_none.net_io_counters = lambda pernic=True: None
    assert sc._collect_traffic(fake_none) == ()

    counter_a = SimpleNamespace(
        bytes_sent=1,
        bytes_recv=2,
        packets_sent=3,
        packets_recv=4,
        errin=5,
        errout=6,
        dropin=7,
        dropout=8,
    )
    counter_b = SimpleNamespace(
        bytes_sent=10,
        bytes_recv=20,
        packets_sent=30,
        packets_recv=40,
        errin=50,
        errout=60,
        dropin=70,
        dropout=80,
    )
    fake = FakePsutil(io={"eth0": counter_a, "lo": counter_b})
    traffic = sc._collect_traffic(fake)
    assert [item.interface for item in traffic] == ["eth0", "lo"]
    assert traffic[0].bytes_received == 2
    assert traffic[0].bytes_sent == 1
    assert traffic[0].packets_received == 4
    assert traffic[0].packets_sent == 3
    assert traffic[0].errors_in == 5
    assert traffic[0].errors_out == 6
    assert traffic[0].drops_in == 7
    assert traffic[0].drops_out == 8


def test_collect_sockets_classification_and_sorting():
    fake = FakePsutil(
        processes={123: "curl", 1: "sshd", 55: RuntimeError("denied")},
        connections=[
            make_conn(
                socket.SOCK_STREAM,
                endpoint("192.168.1.10", 50000),
                endpoint("1.1.1.1", 443),
                "ESTABLISHED",
                123,
            ),
            make_conn(
                socket.SOCK_STREAM,
                endpoint("0.0.0.0", 22),
                (),
                "LISTEN",
                1,
            ),
            make_conn(
                socket.SOCK_DGRAM,
                endpoint("0.0.0.0", 53),
                (),
                "NONE",
                None,
            ),
            make_conn(
                socket.SOCK_DGRAM,
                endpoint("0.0.0.0", 0),
                (),
                "NONE",
                1,
            ),
            make_conn(
                socket.SOCK_DGRAM,
                endpoint("192.168.1.10", 5353),
                endpoint("224.0.0.251", 5353),
                "NONE",
                55,
            ),
            make_conn(
                socket.SOCK_STREAM,
                endpoint("192.168.1.10", 1234),
                (),
                "CLOSE_WAIT",
                None,
                include_pid=False,
            ),
            make_conn(99, endpoint("127.0.0.1", 1), (), "NONE", None),
            make_conn(socket.SOCK_STREAM, None, (), "ESTABLISHED", None),
            make_conn(
                socket.SOCK_STREAM,
                SimpleNamespace(ip=None, port=80),
                (),
                "ESTABLISHED",
                None,
            ),
            make_conn(
                socket.SOCK_STREAM,
                endpoint("::1", 8080),
                (),
                "LISTEN",
                1,
            ),
        ],
    )
    connections, listening = sc._collect_sockets(fake)
    assert len(connections) == 3
    assert [c.local.port for c in connections] == [1234, 50000, 5353]
    assert connections[0].remote is None
    assert connections[0].process is None
    assert connections[0].state == "CLOSE_WAIT"
    assert connections[1].process.name == "curl"
    assert connections[2].protocol == "UDP"
    assert connections[2].remote.port == 5353
    assert connections[2].process.name == ""
    assert len(listening) == 3
    assert [s.local.port for s in listening] == [22, 8080, 53]
    assert listening[0].process.name == "sshd"
    assert listening[2].process is None


def test_process_names_handles_failures():
    fake = FakePsutil(processes={1: "init", 2: RuntimeError("nope")})
    assert sc._process_names(fake, [2, 1, 2]) == {1: "init", 2: ""}


def test_collect_routes_linux_files(tmp_path):
    proc = tmp_path / "proc"
    (proc / "net").mkdir(parents=True)
    (proc / "net" / "route").write_text(
        "Iface\tDestination\tGateway\tFlags\tRefCnt\tUse\tMetric\tMask\n"
        "eth0\t00000000\t0101A8C0\t0003\t0\t0\t100\t00000000\n",
        encoding="utf-8",
    )
    (proc / "net" / "ipv6_route").write_text(
        "00000000000000000000000000000000 00 00000000000000000000000000000000 00 "
        "00000000000000000000000000000000 00000400 00000001 00000000 00000001 eth0\n",
        encoding="utf-8",
    )
    routes = sc._collect_routes("linux", FakeRunner(lambda args: ""), proc)
    assert routes == (
        Route("default", "192.168.1.1", "eth0", 100, "0003", "IPv4"),
        Route("default", "", "eth0", 1024, "00000001", "IPv6"),
    )
    assert sc._collect_routes("linux", FakeRunner(lambda args: ""), tmp_path / "missing") == ()


def test_collect_routes_windows():
    payload = json.dumps(
        [
            {
                "DestinationPrefix": "0.0.0.0/0",
                "NextHop": "192.168.1.1",
                "InterfaceAlias": "Wi-Fi",
                "RouteMetric": 25,
            }
        ]
    )
    runner = FakeRunner(lambda args: payload)
    routes = sc._collect_routes("win32", runner, Path("/nonexistent"))
    assert routes == (Route("default", "192.168.1.1", "Wi-Fi", 25, "", "IPv4"),)
    args, timeout = runner.calls[0]
    assert args == [*sc.POWERSHELL_ARGS, sc.WINDOWS_ROUTES_SCRIPT]
    assert timeout == sc.COMMAND_TIMEOUT_SECONDS


def test_collect_routes_macos():
    def handler(args):
        if args[-1] == "inet":
            return "Destination Gateway Flags Netif\n192.168.1.1 192.168.1.1 UH lo0\n"
        return "Destination Gateway Flags Netif\ndefault fe80::1%en0 UGcg en0\n"

    routes = sc._collect_routes("darwin", FakeRunner(handler), Path("/nonexistent"))
    assert [r.family for r in routes] == ["IPv4", "IPv6"]
    assert routes[0].destination == "192.168.1.1"
    assert routes[1].gateway == "fe80::1"


def test_collect_dns_platforms(tmp_path):
    resolv = tmp_path / "resolv.conf"
    resolv.write_text("nameserver 1.1.1.1\nsearch lan\n", encoding="utf-8")
    assert sc._collect_dns("linux", FakeRunner(lambda args: ""), resolv) == DnsConfig(
        ("1.1.1.1",), ("lan",)
    )
    assert sc._collect_dns("linux", FakeRunner(lambda args: ""), tmp_path / "missing") == DnsConfig()

    mac_dns = sc._collect_dns(
        "darwin",
        FakeRunner(lambda args: "nameserver[0] : 8.8.8.8\nsearch domain[0] : home\n"),
        resolv,
    )
    assert mac_dns == DnsConfig(("8.8.8.8",), ("home",))

    payload = json.dumps(
        {
            "Servers": [{"ServerAddresses": ["9.9.9.9"]}],
            "Global": {"SuffixSearchList": ["lab"]},
        }
    )
    runner = FakeRunner(lambda args: payload)
    win_dns = sc._collect_dns("win32", runner, resolv)
    assert win_dns == DnsConfig(("9.9.9.9",), ("lab",))
    assert runner.calls[0][0] == [*sc.POWERSHELL_ARGS, sc.WINDOWS_DNS_SCRIPT]


def test_collect_neighbors_platforms(tmp_path):
    proc = tmp_path / "proc"
    (proc / "net").mkdir(parents=True)
    (proc / "net" / "arp").write_text(
        "IP address HW type Flags HW address Mask Device\n"
        "192.168.1.1 0x1 0x2 aa:bb:cc:dd:ee:ff * eth0\n",
        encoding="utf-8",
    )
    linux = sc._collect_neighbors("linux", FakeRunner(lambda args: ""), proc)
    assert len(linux) == 1 and linux[0].address == "192.168.1.1"
    assert sc._collect_neighbors("linux", FakeRunner(lambda args: ""), tmp_path / "missing") == ()

    mac = sc._collect_neighbors(
        "darwin",
        FakeRunner(lambda args: "? (10.0.0.1) at 0:1:2:3:4:5 on en0 ifscope [ethernet]\n"),
        proc,
    )
    assert mac[0] == sc.Neighbor("10.0.0.1", "00:01:02:03:04:05", "en0", "")

    payload = json.dumps(
        {
            "IPAddress": "10.0.0.9",
            "LinkLayerAddress": "AA-BB-CC-DD-EE-FF",
            "InterfaceAlias": "Ethernet",
            "State": "Reachable",
        }
    )
    runner = FakeRunner(lambda args: payload)
    win = sc._collect_neighbors("win32", runner, proc)
    assert win[0].address == "10.0.0.9"
    assert win[0].mac_address == "aa:bb:cc:dd:ee:ff"
    assert runner.calls[0][0] == [*sc.POWERSHELL_ARGS, sc.WINDOWS_NEIGHBORS_SCRIPT]


def test_windows_sections_fall_back_to_legacy_commands(tmp_path):
    def handler(args):
        if args[0] == "powershell":
            raise CommandError("no powershell")
        if args == ["netstat", "-rn"]:
            return (
                "Network Destination Netmask Gateway Interface Metric\n"
                " 0.0.0.0 0.0.0.0 192.168.1.1 192.168.1.10 25\n"
            )
        if args == ["ipconfig", "/all"]:
            return (
                "   DNS Servers . . . . . . . . : 1.1.1.1\n"
                "   DNS Suffix Search List . . . : lan\n"
            )
        if args == ["arp", "-a"]:
            return (
                "Interface: 192.168.1.10 --- 0x5\n"
                "  Internet Address Physical Address Type\n"
                "  192.168.1.1 aa-bb-cc-dd-ee-ff dynamic\n"
            )
        raise AssertionError(args)

    runner = FakeRunner(handler)
    assert sc._collect_routes("win32", runner, tmp_path) == (
        Route("default", "192.168.1.1", "192.168.1.10", 25, "", "IPv4"),
    )
    assert sc._collect_dns("win32", runner, tmp_path) == DnsConfig(("1.1.1.1",), ("lan",))
    assert sc._collect_neighbors("win32", runner, tmp_path) == (
        sc.Neighbor("192.168.1.1", "aa:bb:cc:dd:ee:ff", "192.168.1.10", "dynamic"),
    )
    assert [call[0] for call in runner.calls] == [
        [*sc.POWERSHELL_ARGS, sc.WINDOWS_ROUTES_SCRIPT],
        ["netstat", "-rn"],
        [*sc.POWERSHELL_ARGS, sc.WINDOWS_DNS_SCRIPT],
        ["ipconfig", "/all"],
        [*sc.POWERSHELL_ARGS, sc.WINDOWS_NEIGHBORS_SCRIPT],
        ["arp", "-a"],
    ]


def test_windows_unparseable_primary_output_falls_back(tmp_path):
    def handler(args):
        if args[0] == "powershell":
            return "not json"
        return "0.0.0.0 0.0.0.0 192.168.1.1 192.168.1.10 25\n"

    routes = sc._collect_routes("win32", FakeRunner(handler), tmp_path)
    assert routes == (Route("default", "192.168.1.1", "192.168.1.10", 25, "", "IPv4"),)


def test_with_fallback_reports_class_names_for_empty_messages():
    def fail_empty():
        raise CommandError("")

    with pytest.raises(CommandError) as excinfo:
        sc._with_fallback(fail_empty, fail_empty)
    assert str(excinfo.value) == "CommandError; fallback failed: CommandError"


def test_collect_wifi_windows_and_failure():
    text = (
        "    Name : Wi-Fi\n"
        "    State : connected\n"
        "    SSID : HomeNet\n"
        "    Signal : 82%\n"
    )
    links = sc._collect_wifi("win32", FakeRunner(lambda args: text))
    assert links == (WifiLink("Wi-Fi", "HomeNet", 82, ""),)

    def failing(args):
        raise RuntimeError("unexpected")

    assert sc._collect_wifi("win32", FakeRunner(failing)) == ()


def test_collect_wifi_macos():
    ports = (
        "Hardware Port: Wi-Fi\nDevice: en0\n\n"
        "Hardware Port: Wi-Fi\nDevice: en1\n\n"
        "Hardware Port: Wi-Fi\nDevice: en2\n"
    )

    def handler(args):
        if args[:2] == ["networksetup", "-listallhardwareports"]:
            return ports
        device = args[-1]
        if device == "en0":
            return "Current Wi-Fi Network: HomeNet\n"
        if device == "en1":
            raise CommandError("no device")
        return "You are not associated with an AirPort network.\n"

    links = sc._collect_wifi("darwin", FakeRunner(handler))
    assert links == (WifiLink(interface="en0", ssid="HomeNet"),)


def test_collect_wifi_linux_iw():
    def handler(args):
        if args[:2] == ["iw", "dev"] and len(args) == 2:
            return (
                "Interface wlan0\n\ttype managed\n"
                "Interface wlan1\n\ttype managed\n"
                "Interface wlan2\n\ttype managed\n"
            )
        device = args[2]
        if device == "wlan0":
            return "Connected to aa:bb:cc:dd:ee:ff (on wlan0)\nSSID: Home\nsignal: -60 dBm\n"
        if device == "wlan1":
            raise CommandError("missing")
        return "Not connected.\n"

    links = sc._collect_wifi("linux", FakeRunner(handler))
    assert links == (WifiLink("wlan0", "Home", 80, "aa:bb:cc:dd:ee:ff"),)


def test_collect_wifi_linux_falls_back_to_nmcli():
    nmcli_output = "*:FallbackNet:90\n"

    def iw_fails(args):
        if args[0] == "iw":
            raise CommandError("iw missing")
        return nmcli_output

    links = sc._collect_wifi("freebsd", FakeRunner(iw_fails))
    assert links == (WifiLink("", "FallbackNet", 90),)

    def iw_empty(args):
        if args[0] == "iw":
            return ""
        return nmcli_output

    assert sc._collect_wifi("linux", FakeRunner(iw_empty)) == (
        WifiLink("", "FallbackNet", 90),
    )

    def both_fail(args):
        raise CommandError("nothing")

    assert sc._collect_wifi("linux", FakeRunner(both_fail)) == ()


def test_safe_section():
    notes = []
    assert sc._safe_section("X", lambda: 5, 0, notes) == 5
    assert sc._safe_section("X", lambda: (_ for _ in ()).throw(RuntimeError("boom")), 0, notes) == 0
    assert notes[-1].section == "X" and notes[-1].message == "boom"
    assert sc._safe_section("Y", lambda: (_ for _ in ()).throw(RuntimeError()), 0, notes) == 0
    assert notes[-1].message == "RuntimeError"


def _base_fake_psutil():
    return FakePsutil(
        addrs={
            "lo": [make_addr(socket.AF_INET, "127.0.0.1", "255.0.0.0")],
        },
        stats={"lo": make_stats(True, 0, 0, 65536, "up,running")},
        connections=[],
        io={},
        processes={},
    )


def test_collector_collects_snapshot_with_linux_files(tmp_path, sample_host):
    proc = tmp_path / "proc"
    (proc / "net").mkdir(parents=True)
    (proc / "net" / "route").write_text(
        "Iface\tDestination\tGateway\tFlags\tRefCnt\tUse\tMetric\tMask\n"
        "eth0\t00000000\t0101A8C0\t0003\t0\t0\t100\t00000000\n",
        encoding="utf-8",
    )
    resolv = tmp_path / "resolv.conf"
    resolv.write_text("nameserver 1.1.1.1\n", encoding="utf-8")

    runner = FakeRunner(
        lambda args: "" if args[:2] == ["iw", "dev"] else ""
    )
    collector = sc.SystemNetworkCollector(
        runner=runner,
        platform_name="linux",
        proc_root=proc,
        resolv_conf=resolv,
        psutil_module=_base_fake_psutil(),
        host_provider=lambda: sample_host,
    )
    result = collector.collect()
    assert result.notes == ()
    assert result.snapshot.host == sample_host
    assert [i.name for i in result.snapshot.interfaces] == ["lo"]
    assert result.snapshot.routes[0].destination == "default"
    assert result.snapshot.dns == DnsConfig(("1.1.1.1",), ())
    assert result.snapshot.connections == ()
    assert result.snapshot.listening_sockets == ()
    assert result.snapshot.neighbors == ()


def test_collector_records_section_failures(tmp_path, sample_host):
    psutil_fake = _base_fake_psutil()
    psutil_fake.errors = {
        "net_if_addrs": RuntimeError("iface fail"),
        "net_connections": RuntimeError(),
        "net_io_counters": RuntimeError("io fail"),
    }
    collector = sc.SystemNetworkCollector(
        runner=FakeRunner(lambda args: "" if args[:2] == ["iw", "dev"] else ""),
        platform_name="linux",
        proc_root=tmp_path / "missing",
        resolv_conf=tmp_path / "missing",
        psutil_module=psutil_fake,
        host_provider=lambda: sample_host,
    )
    result = collector.collect()
    by_section = {note.section: note.message for note in result.notes}
    assert by_section == {
        "Interfaces": "iface fail",
        "Traffic": "io fail",
        "Connections": "RuntimeError",
    }

    def fail_command(args):
        raise CommandError("no powershell")

    win_collector = sc.SystemNetworkCollector(
        runner=FakeRunner(fail_command),
        platform_name="win32",
        proc_root=tmp_path / "missing",
        resolv_conf=tmp_path / "missing",
        psutil_module=_base_fake_psutil(),
        host_provider=lambda: sample_host,
    )
    win_result = win_collector.collect()
    assert [note.section for note in win_result.notes] == [
        "Routes",
        "DNS",
        "Neighbors",
    ]
    assert all(
        note.message == "no powershell; fallback failed: no powershell"
        for note in win_result.notes
    )


def test_collector_default_construction():
    collector = sc.SystemNetworkCollector()
    assert isinstance(collector._runner, SubprocessRunner)
    assert collector._platform == platform.system()
    assert collector._psutil is psutil
    assert collector._host_provider is sc._host_info

from datetime import datetime, timezone

import pytest
import tkinter as tk

from net_info.domain.models import (
    CollectionNote,
    CollectionResult,
    Connection,
    DnsConfig,
    HostInfo,
    IpAddress,
    ListeningSocket,
    Neighbor,
    NetworkInterface,
    NetworkSnapshot,
    ProcessRef,
    Route,
    SocketEndpoint,
    TrafficCounters,
    WifiLink,
)
from net_info.ui.i18n import set_language


@pytest.fixture(autouse=True)
def reset_language():
    set_language("en")
    yield
    set_language("en")


@pytest.fixture
def tk_root():
    try:
        root = tk.Tk()
    except tk.TclError as exc:  # pragma: no cover - headless environment without xvfb
        pytest.skip(f"Tk unavailable: {exc}")
    root.withdraw()
    yield root
    try:
        root.destroy()
    except tk.TclError:
        pass


@pytest.fixture
def sample_host():
    return HostInfo(
        hostname="test-host",
        os_name="Linux",
        os_version="6.8.0",
        captured_at=datetime(2026, 12, 16, 9, 5, 7, tzinfo=timezone.utc),
    )


@pytest.fixture
def sample_snapshot(sample_host):
    return NetworkSnapshot(
        host=sample_host,
        interfaces=(
            NetworkInterface(
                name="eth0",
                mac_address="00:11:22:33:44:55",
                mtu=1500,
                is_up=True,
                is_running=True,
                speed_mbps=1000,
                duplex="full",
                flags="up,broadcast,running",
                addresses=(
                    IpAddress(
                        "192.168.1.10",
                        "IPv4",
                        "255.255.255.0",
                        "192.168.1.255",
                        24,
                    ),
                    IpAddress("fe80::1", "IPv6", "ffff:ffff:ffff:ffff::", "", 64),
                ),
            ),
            NetworkInterface(
                name="lo",
                mac_address="",
                mtu=65536,
                is_up=True,
                is_running=False,
                speed_mbps=0,
                duplex="unknown",
                flags="",
                addresses=(),
            ),
        ),
        routes=(
            Route("default", "192.168.1.1", "eth0", 100, "UG", "IPv4"),
            Route("fe80::/64", "", "eth0", None, "", "IPv6"),
        ),
        dns=DnsConfig(("1.1.1.1", "8.8.8.8"), ("lan", "example.com")),
        connections=(
            Connection(
                "TCP",
                SocketEndpoint("192.168.1.10", 50000),
                SocketEndpoint("1.1.1.1", 443),
                "ESTABLISHED",
                ProcessRef(123, "curl"),
            ),
            Connection(
                "UDP",
                SocketEndpoint("0.0.0.0", 5353),
                None,
                "NONE",
                None,
            ),
        ),
        listening_sockets=(
            ListeningSocket("TCP", SocketEndpoint("0.0.0.0", 22), ProcessRef(1, "sshd")),
            ListeningSocket("UDP", SocketEndpoint("0.0.0.0", 53), None),
        ),
        neighbors=(
            Neighbor("192.168.1.1", "aa:bb:cc:dd:ee:ff", "eth0", "reachable"),
        ),
        wifi_links=(WifiLink("wlan0", "MyNet", 72, "aa:bb:cc:dd:ee:00"),),
        traffic=(
            TrafficCounters(
                "eth0",
                bytes_sent=1000,
                bytes_received=2000,
                packets_sent=10,
                packets_received=20,
                errors_in=1,
                errors_out=2,
                drops_in=3,
                drops_out=4,
            ),
        ),
    )


@pytest.fixture
def empty_snapshot(sample_host):
    return NetworkSnapshot(host=sample_host)


@pytest.fixture
def sample_notes():
    return (CollectionNote("Connections", "access denied"),)


@pytest.fixture
def sample_result(sample_snapshot, sample_notes):
    return CollectionResult(sample_snapshot, sample_notes)

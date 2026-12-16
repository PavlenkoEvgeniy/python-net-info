from dataclasses import FrozenInstanceError
from datetime import datetime, timezone

import pytest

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


def test_interface_address_filters():
    ipv4 = IpAddress("192.168.1.2", "IPv4")
    ipv6 = IpAddress("fe80::1", "IPv6")
    other = IpAddress("10.0.0.1", "Other")
    interface = NetworkInterface("eth0", addresses=(ipv4, ipv6, other))
    assert interface.ipv4_addresses == (ipv4,)
    assert interface.ipv6_addresses == (ipv6,)


def test_socket_endpoint_formatting():
    assert str(SocketEndpoint("127.0.0.1", 80)) == "127.0.0.1:80"
    assert str(SocketEndpoint("::1", 443)) == "[::1]:443"
    assert str(SocketEndpoint("[::1]", 443)) == "[::1]:443"
    assert str(SocketEndpoint("", 0)) == "*:0"


def test_network_snapshot_defaults():
    host = HostInfo("h", "Linux", "1", datetime.now(timezone.utc))
    snapshot = NetworkSnapshot(host=host)
    assert snapshot.interfaces == ()
    assert snapshot.routes == ()
    assert snapshot.dns == DnsConfig()
    assert snapshot.connections == ()
    assert snapshot.listening_sockets == ()
    assert snapshot.neighbors == ()
    assert snapshot.wifi_links == ()
    assert snapshot.traffic == ()
    result = CollectionResult(snapshot)
    assert result.notes == ()


def test_models_are_immutable():
    endpoint = SocketEndpoint("127.0.0.1", 80)
    with pytest.raises(FrozenInstanceError):
        endpoint.port = 81  # type: ignore[misc]


def test_other_value_objects_are_constructible():
    assert ProcessRef(1, "init").name == "init"
    assert Connection("TCP", SocketEndpoint("127.0.0.1", 1)).remote is None
    assert ListeningSocket("TCP", SocketEndpoint("127.0.0.1", 1)).process is None
    assert Neighbor("10.0.0.1", "aa:bb:cc:dd:ee:ff").interface == ""
    assert Route("default").family == "IPv4"
    assert TrafficCounters("eth0").bytes_sent == 0
    assert WifiLink().ssid == ""
    assert CollectionNote("DNS", "failed").message == "failed"

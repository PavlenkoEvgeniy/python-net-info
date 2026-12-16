from datetime import datetime, timezone

from net_info.application.report import (
    render_txt_report,
    suggest_report_filename,
)
from net_info.domain.models import (
    CollectionNote,
    Connection,
    DnsConfig,
    HostInfo,
    IpAddress,
    ListeningSocket,
    Neighbor,
    NetworkInterface,
    NetworkSnapshot,
    Route,
    SocketEndpoint,
    TrafficCounters,
    WifiLink,
)


def test_full_report_contains_every_section(sample_snapshot, sample_notes):
    text = render_txt_report(sample_snapshot, sample_notes, "9.9.9")
    assert text.startswith("Net Info 9.9.9 - Network Report\n")
    assert "Generated: 2026-12-16 09:05:07+00:00" in text
    assert "Host: test-host" in text
    assert "OS: Linux 6.8.0" in text
    for section in (
        "INTERFACES",
        "CONNECTIONS",
        "LISTENING",
        "ROUTES",
        "DNS",
        "NEIGHBORS",
        "WI-FI",
        "TRAFFIC",
        "NOTES",
    ):
        assert section in text
    assert "Name: eth0" in text
    assert "State: up, running" in text
    assert "IPv4: 192.168.1.10/24 netmask 255.255.255.0 broadcast 192.168.1.255" in text
    assert "IPv6: fe80::1/64 netmask ffff:ffff:ffff:ffff::" in text
    assert "Name: lo" in text
    assert "State: up" in text
    assert "Addresses: -" in text
    assert "curl" in text
    assert "1.1.1.1:443" in text
    assert "sshd" in text
    assert "192.168.1.1" in text
    assert "Servers" in text
    assert "1.1.1.1, 8.8.8.8" in text
    assert "lan, example.com" in text
    assert "MyNet" in text
    assert "72%" in text
    assert "2000" in text
    assert "- [Connections] access denied" in text
    assert text.endswith("\n")


def test_empty_report_marks_empty_sections(sample_host):
    snapshot = NetworkSnapshot(host=sample_host)
    text = render_txt_report(snapshot, (), "0.1.0")
    assert "INTERFACES\n" + "=" * 80 + "\n(none)" in text
    assert "CONNECTIONS\n" + "=" * 80 + "\n(none)" in text
    assert "LISTENING\n" + "=" * 80 + "\n(none)" in text
    assert "ROUTES\n" + "=" * 80 + "\n(none)" in text
    assert "NEIGHBORS\n" + "=" * 80 + "\n(none)" in text
    assert "WI-FI\n" + "=" * 80 + "\n(none)" in text
    assert "TRAFFIC\n" + "=" * 80 + "\n(none)" in text
    assert "NOTES\n" + "=" * 80 + "\n(none)" in text
    assert "(none)" in text.split("DNS\n" + "=" * 80 + "\n")[1]


def test_report_handles_optional_fields_and_missing_values(sample_host):
    snapshot = NetworkSnapshot(
        host=HostInfo("h", "Windows", "", sample_host.captured_at),
        interfaces=(
            NetworkInterface(
                name="wlan0",
                mac_address="",
                mtu=1500,
                is_up=False,
                is_running=False,
                speed_mbps=0,
                duplex="",
                flags="",
                addresses=(IpAddress("10.0.0.2", "IPv4"),),
            ),
        ),
        connections=(
            Connection(
                "UDP",
                SocketEndpoint("0.0.0.0", 5353),
                None,
                "",
                None,
            ),
            Connection(
                "TCP",
                SocketEndpoint("::1", 1),
                SocketEndpoint("::2", 2),
                "ESTABLISHED",
                None,
            ),
        ),
        listening_sockets=(
            ListeningSocket("TCP", SocketEndpoint("0.0.0.0", 80), None),
        ),
        routes=(Route("default"),),
        dns=DnsConfig(),
        neighbors=(Neighbor("10.0.0.1", "", "", ""),),
        wifi_links=(WifiLink(),),
        traffic=(
            TrafficCounters(
                "eth0",
                bytes_sent=1,
                bytes_received=2,
                packets_sent=3,
                packets_received=4,
                errors_in=5,
                errors_out=6,
                drops_in=7,
                drops_out=8,
            ),
        ),
    )
    text = render_txt_report(snapshot, (), "0.1.0")
    assert "OS: Windows\n" in text
    assert "State: down" in text
    assert "MAC: -" in text
    assert "Duplex: -" in text
    assert "Flags: -" in text
    assert "IPv4: 10.0.0.2" in text
    assert "Protocol" in text and "Remote" in text and "State" in text
    assert "UDP" in text and "5353" in text
    assert "TCP" in text and "[::1]:1" in text
    assert "80" in text
    assert "0.0.0.0:80" in text
    assert "DNS" in text and "(none)" in text
    assert "WI-FI" in text and "SSID" in text


def test_render_connection_without_process_and_empty_state():
    snapshot = NetworkSnapshot(
        host=HostInfo("h", "Linux", "1", datetime(2026, 1, 1, tzinfo=timezone.utc)),
        connections=(Connection("UDP", SocketEndpoint("127.0.0.1", 1), None, "", None),),
    )
    text = render_txt_report(snapshot, (), "0.1.0")
    assert "127.0.0.1:1" in text
    assert "UDP" in text


def test_suggest_report_filename():
    moment = datetime(2026, 12, 16, 9, 5, 7, tzinfo=timezone.utc)
    assert suggest_report_filename("my-pc", moment) == "net-info-my-pc-20261216-090507.txt"
    assert (
        suggest_report_filename("  bad host/name!  ", moment)
        == "net-info-bad-host-name-20261216-090507.txt"
    )
    assert suggest_report_filename("", moment) == "net-info-host-20261216-090507.txt"

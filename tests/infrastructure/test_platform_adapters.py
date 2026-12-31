import json

import pytest

from net_info.infrastructure import platform_adapters as pa
from net_info.domain.models import DnsConfig, Neighbor, Route, WifiLink


# --- normalize_mac ---


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("", ""),
        ("(incomplete)", ""),
        ("aa:bb:cc:dd:ee:ff", "aa:bb:cc:dd:ee:ff"),
        ("AA-BB-CC-DD-EE-FF", "aa:bb:cc:dd:ee:ff"),
        ("0:11:22:33:44:55", "00:11:22:33:44:55"),
        ("aa:bb:cc:dd:ee", ""),
        ("aa:bb:cc:dd:ee:gg", ""),
        ("aa:bb:cc:dd:ee:fff", ""),
        ("aa:bb:cc:dd:ee:", ""),
    ],
)
def test_normalize_mac(raw, expected):
    assert pa.normalize_mac(raw) == expected


# --- Linux proc files ---


def test_parse_proc_route():
    text = (
        "Iface\tDestination\tGateway\tFlags\tRefCnt\tUse\tMetric\tMask\tMTU\n"
        "wlp2s0\t00000000\t01FAA8C0\t0003\t0\t0\t600\t00000000\t0\n"
        "docker0\t000011AC\t00000000\t0001\t0\t0\t0\t0000FFFF\t0\n"
        "bad\tline\n"
        "badhex\tzzzzzzzz\t00000000\t0001\t0\t0\t0\t0000FFFF\t0\n"
        "short\t0000\t00000000\t0001\t0\t0\t0\t0000FFFF\t0\n"
        "badmask\t000011AC\t00000000\t0001\t0\t0\t0\t01020304\t0\n"
        "nonmetric\t000011AC\t00000000\t0001\t0\t0\tabc\t0000FFFF\t0\n"
    )
    routes = pa.parse_proc_route(text)
    assert len(routes) == 3
    assert routes[0] == Route("default", "192.168.250.1", "wlp2s0", 600, "0003", "IPv4")
    assert routes[1] == Route("172.17.0.0/16", "", "docker0", 0, "0001", "IPv4")
    assert routes[2].metric is None


def test_parse_proc_ipv6_route():
    text = (
        "fe800000000000000000000000000000 40 00000000000000000000000000000000 00 "
        "00000000000000000000000000000000 00000400 00000001 00000000 00000001 wlp2s0\n"
        "00000000000000000000000000000000 00 00000000000000000000000000000000 00 "
        "00000000000000000000000000000000 ffffffff 00000001 00000000 00200200 lo\n"
        "short line\n"
        "zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz 40 00000000000000000000000000000000 00 "
        "00000000000000000000000000000000 00000400 00000001 00000000 00000001 eth0\n"
        "00000000000000000000000000000001 80 00000000000000000000000000000000 00 "
        "00000000000000000000000000000000 badmetric 00000001 00000000 00000001 eth0\n"
        "0000 00 00000000000000000000000000000000 00 "
        "00000000000000000000000000000000 00000001 00000001 00000000 00000001 eth0\n"
    )
    routes = pa.parse_proc_ipv6_route(text)
    assert len(routes) == 2
    assert routes[0].destination == "fe80::/64"
    assert routes[0].gateway == ""
    assert routes[0].interface == "wlp2s0"
    assert routes[0].metric == 1024
    assert routes[0].family == "IPv6"
    assert routes[1].destination == "default"
    assert routes[1].interface == "lo"


def test_parse_proc_arp():
    text = (
        "IP address       HW type     Flags       HW address            Mask     Device\n"
        "192.168.250.115  0x1         0x2         6c:4c:bc:34:23:6c     *        wlp2s0\n"
        "192.168.250.200  0x1         0x0         00:00:00:00:00:00     *        wlp2s0\n"
        "192.168.250.201  0x1         0x2         invalid               *        wlp2s0\n"
        "192.168.250.202  0x1         zz          6c:4c:bc:34:23:6c     *        wlp2s0\n"
        "short line\n"
    )
    neighbors = pa.parse_proc_arp(text)
    assert neighbors == (
        Neighbor("192.168.250.115", "6c:4c:bc:34:23:6c", "wlp2s0", "complete"),
    )


def test_parse_resolv_conf():
    text = (
        "# comment\n"
        "; other comment\n"
        "\n"
        "nameserver 1.1.1.1\n"
        "nameserver 1.1.1.1\n"
        "nameserver\n"
        "search lan example.com\n"
        "search .\n"
        "domain local\n"
        "domain\n"
        "options edns0\n"
    )
    dns = pa.parse_resolv_conf(text)
    assert dns.servers == ("1.1.1.1",)
    assert dns.search_domains == ("lan", "example.com", "local")


# --- macOS parsers ---


def test_parse_netstat_routes():
    text = (
        "Routing tables\n"
        "\n"
        "Internet:\n"
        "Destination        Gateway            Flags               Netif Expire\n"
        "default            192.168.1.1        UGScg                 en0\n"
        "127.0.0.1         127.0.0.1          UH                    lo0\n"
        "short line\n"
    )
    routes = pa.parse_netstat_routes(text, "IPv4")
    assert routes == (
        Route("default", "192.168.1.1", "en0", None, "UGScg", "IPv4"),
        Route("127.0.0.1", "127.0.0.1", "lo0", None, "UH", "IPv4"),
    )
    v6 = pa.parse_netstat_routes(
        "Destination                             Gateway                         Flags               Netif Expire\n"
        "default                                 fe80::1%en0                     UGcg                en0\n",
        "IPv6",
    )
    assert v6 == (Route("default", "fe80::1", "en0", None, "UGcg", "IPv6"),)


def test_parse_arp_an():
    text = (
        "? (192.168.1.1) at 0:11:22:33:44:55 on en0 ifscope [ethernet]\n"
        "? (192.168.1.2) at (incomplete) on en0 ifscope [ethernet]\n"
        "no match line\n"
    )
    neighbors = pa.parse_arp_an(text)
    assert neighbors == (Neighbor("192.168.1.1", "00:11:22:33:44:55", "en0", ""),)


def test_parse_scutil_dns():
    text = (
        "DNS configuration\n"
        "resolver #1\n"
        "  nameserver[0] : 192.168.1.1\n"
        "  nameserver[1] : 192.168.1.1\n"
        "  search domain[0] : lan\n"
        "  search domain[1] : example.com\n"
        "  if_index : 14\n"
    )
    dns = pa.parse_scutil_dns(text)
    assert dns == DnsConfig(("192.168.1.1",), ("lan", "example.com"))


def test_parse_macos_wifi_devices():
    text = (
        "Hardware Port: Wi-Fi\n"
        "Device: en0\n"
        "Ethernet Address: aa:bb:cc:dd:ee:ff\n"
        "\n"
        "Hardware Port: Ethernet\n"
        "Device: en1\n"
        "\n"
        "Hardware Port: AirPort\n"
        "Device: en2\n"
        "\n"
        "Hardware Port: Thunderbolt\n"
        "No Device Here: x\n"
        "\n"
        "Hardware Port: Wi-Fi\n"
        "Device: en0\n"
    )
    assert pa.parse_macos_wifi_devices(text) == ("en0", "en2")


def test_parse_macos_wifi_network():
    link = pa.parse_macos_wifi_network("Current Wi-Fi Network: MyNet\n", "en0")
    assert link == WifiLink(interface="en0", ssid="MyNet")
    assert pa.parse_macos_wifi_network("You are not associated with an AirPort network.\n", "en0") is None
    assert pa.parse_macos_wifi_network("Current Wi-Fi Network: \n", "en0") is None


# --- Wi-Fi adapters ---


def test_dbm_to_percent():
    assert pa.dbm_to_percent(-50) == 100
    assert pa.dbm_to_percent(-85) == 30
    assert pa.dbm_to_percent(-120) == 0
    assert pa.dbm_to_percent(-90) == 20


def test_parse_iw_dev():
    text = (
        "phy#0\n"
        "\tUnnamed/non-netdev interface\n"
        "\t\ttype P2P-device\n"
        "\tInterface wlp2s0\n"
        "\t\tifindex 3\n"
        "\t\ttype managed\n"
        "\tInterface wlp2s0\n"
        "\t\ttype managed\n"
        "\tInterface other\n"
        "\t\ttype AP\n"
        "\tInterface dangling\n"
    )
    assert pa.parse_iw_dev(text) == ("wlp2s0",)


def test_parse_iw_link():
    connected = (
        "Connected to 6c:4c:bc:34:23:6e (on wlp2s0)\n"
        "\tSSID: Master_5G\n"
        "\tsignal: -85 dBm\n"
    )
    assert pa.parse_iw_link(connected, "wlp2s0") == WifiLink(
        interface="wlp2s0",
        ssid="Master_5G",
        signal_percent=30,
        bssid="6c:4c:bc:34:23:6e",
    )
    assert pa.parse_iw_link("Not connected.\n", "wlp2s0") is None
    assert pa.parse_iw_link("Connected to 00:11:22:33:44:55 (on wlp2s0)\n", "wlp2s0") is None
    no_signal = pa.parse_iw_link("\tSSID: Hidden\n", "wlan0")
    assert no_signal == WifiLink(interface="wlan0", ssid="Hidden", signal_percent=None, bssid="")


def test_parse_nmcli_wifi():
    text = (
        "*:My\\:Net:87\n"
        ":Other:50\n"
        "*::40\n"
        "*:NoSignal:abc\n"
        "short\n"
        "*:Escaped\\\\Name:10\n"
        "*:Trailing\\\\\n"
    )
    links = pa.parse_nmcli_wifi(text)
    assert links[0] == WifiLink(interface="", ssid="My:Net", signal_percent=87)
    assert links[1] == WifiLink(interface="", ssid="NoSignal", signal_percent=None)
    assert links[2] == WifiLink(interface="", ssid="Escaped\\Name", signal_percent=10)


def test_split_nmcli_trailing_backslash():
    assert pa._split_nmcli("a:b\\") == ["a", "b\\"]


# --- Windows parsers ---


def test_parse_windows_routes():
    payload = [
        {
            "DestinationPrefix": "0.0.0.0/0",
            "NextHop": "192.168.1.1",
            "InterfaceAlias": "Wi-Fi",
            "RouteMetric": 25,
        },
        {
            "DestinationPrefix": "::/0",
            "NextHop": "::",
            "InterfaceAlias": "Ethernet",
            "RouteMetric": "bad",
        },
        {
            "DestinationPrefix": "10.0.0.0/8",
            "NextHop": "0.0.0.0",
            "InterfaceAlias": None,
            "RouteMetric": None,
        },
        {"DestinationPrefix": None},
        {"DestinationPrefix": ""},
        "not-a-dict",
    ]
    routes = pa.parse_windows_routes(json.dumps(payload))
    assert routes[0] == Route("default", "192.168.1.1", "Wi-Fi", 25, "", "IPv4")
    assert routes[1] == Route("default", "", "Ethernet", None, "", "IPv6")
    assert routes[2] == Route("10.0.0.0/8", "", "", None, "", "IPv4")
    assert len(routes) == 3
    single = pa.parse_windows_routes(
        json.dumps(
            {
                "DestinationPrefix": "10.0.0.0/8",
                "NextHop": " ",
                "InterfaceAlias": " eth0 ",
            }
        )
    )
    assert single == (Route("10.0.0.0/8", "", "eth0", None, "", "IPv4"),)
    assert pa.parse_windows_routes("5") == ()
    assert pa.parse_windows_routes("null") == ()


def test_parse_windows_dns():
    payload = {
        "Servers": [
            {"ServerAddresses": ["1.1.1.1", "8.8.8.8", "", None]},
            {"ServerAddresses": "9.9.9.9"},
            "not-a-dict",
        ],
        "Global": {"SuffixSearchList": ["lan", ""], "Domain": "example.com"},
    }
    assert pa.parse_windows_dns(json.dumps(payload)) == DnsConfig(
        ("1.1.1.1", "8.8.8.8", "9.9.9.9"), ("lan", "example.com")
    )
    single = {
        "Servers": {"ServerAddresses": "1.1.1.1"},
        "Global": {"SuffixSearchList": "lan", "Domain": ""},
    }
    assert pa.parse_windows_dns(json.dumps(single)) == DnsConfig(("1.1.1.1",), ("lan",))
    assert pa.parse_windows_dns(json.dumps({"Servers": "bad"})) == DnsConfig()
    assert pa.parse_windows_dns(json.dumps({"Global": "bad"})) == DnsConfig()
    assert pa.parse_windows_dns("not json") == DnsConfig()
    assert pa.parse_windows_dns("[]") == DnsConfig()


def test_parse_windows_neighbors():
    payload = [
        {
            "IPAddress": "192.168.1.1",
            "LinkLayerAddress": "AA-BB-CC-DD-EE-FF",
            "InterfaceAlias": "Wi-Fi",
            "State": "Reachable",
        },
        {"IPAddress": None, "LinkLayerAddress": "AA-BB-CC-DD-EE-FF"},
        {"IPAddress": "10.0.0.1", "LinkLayerAddress": ""},
        {"IPAddress": "10.0.0.2", "LinkLayerAddress": "bad", "InterfaceAlias": 5, "State": 1},
        "skip",
    ]
    neighbors = pa.parse_windows_neighbors(json.dumps(payload))
    assert neighbors == (
        Neighbor("192.168.1.1", "aa:bb:cc:dd:ee:ff", "Wi-Fi", "Reachable"),
    )
    single = {
        "IPAddress": "10.0.0.3",
        "LinkLayerAddress": "00:11:22:33:44:55",
        "InterfaceAlias": None,
        "State": None,
    }
    assert pa.parse_windows_neighbors(json.dumps(single)) == (
        Neighbor("10.0.0.3", "00:11:22:33:44:55", "", ""),
    )
    assert pa.parse_windows_neighbors("null") == ()


def test_parse_windows_netstat_routes():
    text = (
        "Active Routes:\n"
        "Network Destination        Netmask          Gateway       Interface  Metric\n"
        "          0.0.0.0          0.0.0.0      192.168.1.1    192.168.1.100     25\n"
        "        192.168.1.0    255.255.255.0         On-link     192.168.1.100    281\n"
        "        127.0.0.1  255.255.255.255         On-link         127.0.0.1    331\n"
        "         10.1.0.0       255.0.0.0           0.0.0.0       10.1.0.5\n"
        "       10.0.0.0      255.0.255.0         0.0.0.0       10.0.0.1\n"
        "short\n"
        "IPv6 Route Table\n"
        "Active Routes:\n"
        " If Metric Network Destination      Gateway\n"
        "  4    281 ::/0                     fe80::1%4\n"
        "  4    281 ::1/128                  On-link\n"
        "  4    281 2001:db8::/32            ::\n"
        "  4    281 garbage line here\n"
    )
    routes = pa.parse_windows_netstat_routes(text)
    assert routes == (
        Route("default", "192.168.1.1", "192.168.1.100", 25, "", "IPv4"),
        Route("192.168.1.0/24", "", "192.168.1.100", 281, "", "IPv4"),
        Route("127.0.0.1/32", "", "127.0.0.1", 331, "", "IPv4"),
        Route("10.0.0.0/8", "", "10.1.0.5", None, "", "IPv4"),
        Route("default", "fe80::1", "4", 281, "", "IPv6"),
        Route("::1/128", "", "4", 281, "", "IPv6"),
        Route("2001:db8::/32", "", "4", 281, "", "IPv6"),
    )
    assert pa.parse_windows_netstat_routes("") == ()


def test_parse_windows_ipconfig_dns_english_and_russian():
    text = (
        "Windows IP Configuration\n"
        "   Host Name . . . . . . . . . . . . : DESKTOP\n"
        "\n"
        "Ethernet adapter Ethernet:\n"
        "   Connection-specific DNS Suffix  . : lan\n"
        "   DNS Servers . . . . . . . . . . . : 192.168.1.1\n"
        "                                       192.168.1.2\n"
        "                                       fec0:0:0:ffff::1%1\n"
        "   Primary DNS Suffix  . . . . . . . : corp.local\n"
        "   DNS Suffix Search List. . . . . . : corp.local, lan\n"
        "   DNS Enabled For WINS Resolution  . : No\n"
        "   Register this connection's addresses in DNS : Yes\n"
        "   NetBIOS over Tcpip . . . . . . . . : Enabled\n"
        "   no colon line\n"
        "\n"
        "Адаптер Ethernet:\n"
        "   DNS-серверы . . . . . . . . . . . : 10.0.0.1\n"
        "   DNS-суффикс подключения . . . . . : home.lan\n"
        "   Список поиска DNS-суффиксов . . . : home.lan, lab.lan\n"
        "   DNS-серверы . . . . . . . . . . . :\n"
    )
    assert pa.parse_windows_ipconfig_dns(text) == DnsConfig(
        ("192.168.1.1", "192.168.1.2", "fec0:0:0:ffff::1%1", "10.0.0.1"),
        ("lan", "corp.local", "home.lan", "lab.lan"),
    )
    assert pa.parse_windows_ipconfig_dns("") == DnsConfig()


def test_parse_windows_arp():
    text = (
        "Interface: 192.168.1.100 --- 0x5\n"
        "  Internet Address      Physical Address      Type\n"
        "  192.168.1.1           a4-2b-8c-11-22-33     dynamic\n"
        "  192.168.1.255         ff-ff-ff-ff-ff-ff     static\n"
        "  192.168.1.52          aa-bb-cc-dd-ee-02     other\n"
        "  192.168.1.51          aa-bb-cc-dd-ee-01\n"
        "  bad-address           aa-bb-cc-dd-ee-ff     dynamic\n"
        "  192.168.1.50          not-a-mac             dynamic\n"
        "  short\n"
        "  ---\n"
        "\n"
        "Интерфейс: 10.0.0.5 --- 0x9\n"
        "  IP-адрес              Физический адрес      Тип\n"
        "  10.0.0.1              aa-bb-cc-dd-ee-ff     динамический\n"
        "  10.0.0.2              aa-bb-cc-dd-ee-00     статический\n"
    )
    assert pa.parse_windows_arp(text) == (
        Neighbor("192.168.1.1", "a4:2b:8c:11:22:33", "192.168.1.100", "dynamic"),
        Neighbor("192.168.1.255", "ff:ff:ff:ff:ff:ff", "192.168.1.100", "static"),
        Neighbor("192.168.1.52", "aa:bb:cc:dd:ee:02", "192.168.1.100", "other"),
        Neighbor("192.168.1.51", "aa:bb:cc:dd:ee:01", "192.168.1.100", ""),
        Neighbor("10.0.0.1", "aa:bb:cc:dd:ee:ff", "10.0.0.5", "dynamic"),
        Neighbor("10.0.0.2", "aa:bb:cc:dd:ee:00", "10.0.0.5", "static"),
    )
    assert pa.parse_windows_arp("") == ()


def test_parse_netsh_wifi_english():
    text = (
        "There is 1 interface on the system:\n"
        "\n"
        "    Name                   : Wi-Fi\n"
        "    State                  : connected\n"
        "    SSID                   : HomeNet\n"
        "    AP BSSID               : aa:bb:cc:dd:ee:ff\n"
        "    Signal                 : 82%\n"
        "    Profile                : HomeNet\n"
        "    no colon line\n"
    )
    assert pa.parse_netsh_wifi(text) == (
        WifiLink("Wi-Fi", "HomeNet", 82, "aa:bb:cc:dd:ee:ff"),
    )


def test_parse_netsh_wifi_russian_multiple_and_states():
    text = (
        "Interface name : Wi-Fi\n"
        "    Имя            : Wi-Fi\n"
        "    Состояние      : подключено\n"
        "    Имя SSID       : Домашняя\n"
        "    Сигнал         : 70%\n"
        "    BSSID          : 00:11:22:33:44:55\n"
        "    Имя            : Wi-Fi 2\n"
        "    Состояние      : отключено\n"
        "    SSID           : Other\n"
        "    Signal         : unknown\n"
        "    Name           : Wi-Fi 3\n"
        "    State          : connected\n"
        "    SSID           : Third\n"
    )
    links = pa.parse_netsh_wifi(text)
    # The first block is flushed when the second Name appears; its pending
    # interface is used because the block itself has a Name too.
    assert len(links) == 2
    assert links[0] == WifiLink("Wi-Fi", "Домашняя", 70, "00:11:22:33:44:55")
    assert links[1] == WifiLink("Wi-Fi 3", "Third", None, "")


def test_parse_netsh_wifi_pending_interface_and_no_ssid():
    text = (
        "Interface name : Wi-Fi\n"
        "    State          : connected\n"
        "    SSID           : NoNameBlock\n"
    )
    assert pa.parse_netsh_wifi(text) == (WifiLink("Wi-Fi", "NoNameBlock"),)
    assert pa.parse_netsh_wifi("    State : connected\n") == ()

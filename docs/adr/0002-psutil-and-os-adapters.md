# 0002 — psutil plus best-effort OS adapters for collection

## Status

Accepted — 2026-12-16

## Context

The application must collect interfaces/addresses, sockets with PID and process names,
and traffic counters on Linux, Windows, and macOS. Routes, DNS configuration, ARP
neighbours, and the current Wi-Fi link are not all available through one portable
library. Collection must stay read-only, must not request elevation, and must not fail
as a whole when one piece is unavailable.

## Decision

Use `psutil` as the single third-party runtime dependency for interfaces, addresses,
interface stats, traffic counters, inet connections, and process names. Implement the
remaining sections as small pure parsers over platform data:

- Linux: `/proc/net/route`, `/proc/net/ipv6_route`, `/etc/resolv.conf`,
  `/proc/net/arp`, `iw dev` / `iw dev <if> link` with an `nmcli` fallback.
- macOS: `netstat -rn`, `scutil --dns`, `arp -an`, `networksetup`.
- Windows: PowerShell `Get-NetRoute`, `Get-DnsClientServerAddress` /
  `Get-DnsClientGlobalSetting`, `Get-NetNeighbor` as JSON, with fallbacks to
  `netstat -rn`, `ipconfig /all`, and `arp -a` when PowerShell is blocked or its
  output cannot be parsed; and `netsh wlan show interfaces` (English/Russian labels).

Every section is wrapped so an exception becomes a `CollectionNote` and an empty section.
Wi-Fi is best effort and never produces an error note. Command execution is isolated in
`SubprocessRunner` with timeouts and UTF-8 decoding with replacement.

## Consequences

- The runtime stays light: no Pillow, no extra networking library; Tk 8.6 loads the PNG
  icon natively.
- Parsers are testable with text fixtures; platform branches are covered by injecting
  the platform name and a fake command runner.
- Locale-dependent command output (notably Windows `netsh`) is parsed best effort; if a
  label is unexpected, Wi-Fi links are simply absent.
- Unprivileged runs may show fewer PIDs/connections on some systems; the UI reports
  access errors as notes instead of escalating privileges.
- On locked-down Windows machines where PowerShell is blocked, routes, DNS, and
  neighbours still come from legacy commands; only when both attempts fail is a note
  recorded, naming both failure reasons.

## Alternatives considered

- **Parsing `ipconfig`/`ifconfig`/`netstat` on every OS** — localized and fragile for
  interfaces and sockets; rejected in favor of psutil.
- **Platform-specific native libraries (WMI, SystemConfiguration, netlink)** — more
  code and bindings than the read-only inventory needs.
- **Requiring root for complete socket PIDs** — conflicts with the unprivileged,
  read-only product promise.

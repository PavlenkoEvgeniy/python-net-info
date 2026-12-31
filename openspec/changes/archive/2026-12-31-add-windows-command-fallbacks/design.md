# Design

## Context

See proposal.md for motivation. Windows collection in `SystemNetworkCollector` runs
three PowerShell queries (`Get-NetRoute`, `Get-DnsClientServerAddress` /
`Get-DnsClientGlobalSetting`, `Get-NetNeighbor`) through `CommandRunner`. A failure
raises `CommandError`, which `_safe_section` turns into a note and an empty section.
Parsing already lives in pure functions in `platform_adapters.py`.

## Goals / Non-Goals

**Goals:**

- Recover Routes, DNS, and Neighbors on Windows without PowerShell using only tools
  present on standard Windows installs (`netstat`, `ipconfig`, `arp`).
- Keep parsers pure and testable with text fixtures.
- Keep the single-attempt behavior and note semantics on every other platform.

**Non-Goals:**

- Replacing PowerShell when it works; its JSON output is locale-independent and is
  still preferred.
- Parsing legacy tools for interfaces, connections, traffic, or Wi-Fi (already
  PowerShell-free).
- Supporting every Windows UI language in the legacy parsers; English and Russian are
  required, other locales degrade gracefully.

## Decisions

- **Fallback trigger**: run the fallback only when the primary attempt raises
  `CommandError` (command missing/blocked/non-zero exit) or `ValueError` (unparseable
  output such as a policy message printed with exit code 0). Fallback is attempted at
  most once per section.
- **Fallback commands**:
  - Routes: `netstat -rn` once; parse the IPv4 route table rows
    (`destination netmask gateway interface metric`) into CIDR destinations and the
    IPv6 table rows (`if metric destination gateway`) into prefix destinations.
    Localized `On-link` gateways are not IP addresses, so non-IP gateways become an
    empty string. Interface for IPv6 is the interface index.
  - DNS: `ipconfig /all`; split each line at the first colon, treat keys containing
    `DNS` as DNS-related, values that are IP addresses as servers (plus following
    unlabeled lines containing only IP addresses), and non-IP values of keys
    containing `suffix`/`суффикс` as search domains. This matches English and Russian
    ipconfig output without hardcoding full labels.
  - Neighbors: `arp -a`; section headers are lines ending with an interface marker
    (`--- 0x...`); the interface address is the first token after the first colon.
    Rows are recognized by a leading IP address followed by a MAC address and a
    localized type; dynamic/static types are normalized to `dynamic`/`static`.
- **Double-failure note**: when the fallback also fails, raise a single `CommandError`
  whose message combines both reasons (`primary; fallback failed: secondary`) so
  `_safe_section` records one note. Existing section names stay unchanged.
- **Alternatives considered**: reading the registry for DNS (more privileged-looking
  and harder to test), `netsh` for IPv6 neighbors (localized labels and still
  PowerShell-free, but `arp -a` was requested and covers IPv4), and native WinAPI via
  ctypes (more code and no pure text fixtures).

## Risks / Trade-offs

- [Locale-specific output] → match on `DNS` token and IP/domain shape rather than
  full labels; document English/Russian support; failures degrade to notes.
- [Windows `netstat -rn` omitting IPv6 on some builds] → parser handles both tables
  when present; absence simply yields IPv4 routes only, matching what the OS prints.
- [Fallback adds latency when PowerShell is blocked] → each command is bounded by the
  existing 10-second timeout and runs off the UI thread.

## Migration Plan

No data migration. Ship with the next minor release; existing PowerShell path stays
first, so current users see no behavior change.

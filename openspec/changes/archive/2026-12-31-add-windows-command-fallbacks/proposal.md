# Proposal

## Why

On Windows machines managed by a system administrator, PowerShell is often blocked
(AppLocker/WDAC, Constrained Language Mode, or removed). Net Info then reports empty
Routes, DNS, and Neighbors sections with collection notes, while the rest of the
snapshot still works. The legacy Windows tools (`netstat`, `arp`, `ipconfig`) are
available on those machines and expose the same data.

## What Changes

- Routes on Windows fall back to `netstat -rn` when the PowerShell command fails or its
  output cannot be parsed.
- DNS on Windows falls back to `ipconfig /all` under the same condition, including
  English and Russian labels.
- Neighbors on Windows fall back to `arp -a` under the same condition, including
  English and Russian labels.
- A failed PowerShell attempt followed by a successful fallback produces no collection
  note. When both attempts fail, the section stays empty and the single collection note
  names both failure reasons.
- New pure parsers cover the legacy command formats; non-Windows platforms are
  unchanged.

## Capabilities

### New Capabilities

### Modified Capabilities

- `network-inventory`: Windows routes, DNS, and neighbors fall back to legacy OS
  commands when PowerShell is unavailable or fails, and double failures are reported
  in one note.

## Impact

- `src/net_info/infrastructure/system_collector.py` — Windows collection paths and
  fallback orchestration.
- `src/net_info/infrastructure/platform_adapters.py` — parsers for Windows
  `netstat -rn`, `ipconfig /all`, and `arp -a` output.
- `tests/infrastructure/` — parser and collector coverage.
- `docs/adr/0002-psutil-and-os-adapters.md` — note the fallback commands.

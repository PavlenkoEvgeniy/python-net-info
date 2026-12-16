# 0001 — Layered DDD structure for the network inventory package

## Status

Accepted — 2026-12-16

## Context

Net Info is a greenfield desktop application that gathers data from different operating
systems (psutil, `/proc` files, PowerShell, `netstat`, `scutil`, `arp`, `iw`, `nmcli`,
`netsh`), renders it in Tkinter, exports a text report, and checks GitHub releases for
updates. Without a clear structure, OS command parsing, UI widget code, and release
policy would blend into a small number of modules and become difficult to test headless
and on other platforms.

## Decision

Use one bounded context, **Network Inventory**, with four layers and an inward dependency
rule:

```
ui  ──────────────┐
infrastructure ───┼──► application ──► domain
```

- `domain/` contains immutable network and release value objects, `NetworkSnapshot` as
  the snapshot aggregate, `CollectionResult` with notes, and the pure download-selection
  policy. It imports only the standard library.
- `application/` defines ports (`NetworkCollector`, `ReportWriter`, `ReleaseFeed`) and
  use cases (`CollectNetworkSnapshot`, `render_txt_report` / `ExportTxtReport`,
  `CheckForUpdates`).
- `infrastructure/` implements ports with psutil, OS files/commands, the filesystem,
  GitHub over HTTPS, settings persistence, and the browser.
- `ui/` is the Tkinter adapter; `net_info/app.py` is the composition root.

Platform-specific command output is parsed by pure functions in
`infrastructure/platform_adapters.py`, fed by files, commands, or test fixtures. Collectors
inject psutil, the command runner, platform name, and file paths so every branch can be
tested without touching the host. Sections are collected independently; failures become
collection notes.

## Consequences

- Domain and application tests run without a display and without OS commands.
- Cross-platform parsers and their error branches are unit-testable with fixtures.
- The UI owns no network or filesystem logic; workers talk to Tk only through a queue
  polled on the main thread.
- There is a small amount of indirection (ports, use cases) for a desktop app, accepted
  in exchange for clear seams and testability.
- Adding a new snapshot section means adding a domain model field, a collector/parser,
  a UI table, report rendering, and tests — the layers stay explicit.

## Alternatives considered

- **Flat package like the sibling `python-image-manipulator`** — worked for two tools,
  but would mix OS parsing, UI, and release logic.
- **Full hexagonal architecture with a DI container** — not justified for one bounded
  context and a handful of dependencies; the composition root in `app.py` wires them
  directly.
- **Shelling out to OS commands for everything** — avoids psutil but is less portable
  and more fragile for socket/process information; psutil is the single runtime
  dependency and small pure adapters cover the gaps.

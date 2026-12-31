# Tasks

## 1. Legacy Windows parsers

- [x] 1.1 Add `parse_windows_netstat_routes` for IPv4 and IPv6 tables and cover it with English and Russian fixtures in `tests/infrastructure/test_platform_adapters.py`
- [x] 1.2 Add `parse_windows_ipconfig_dns` for English/Russian `ipconfig /all` output including continuation server lines and suffix lists, with parser tests
- [x] 1.3 Add `parse_windows_arp` for `arp -a` output with multiple interfaces and English/Russian types, with parser tests

## 2. Collector fallback wiring

- [x] 2.1 Add a fallback helper and switch `_collect_routes`, `_collect_dns`, and `_collect_neighbors` on Windows to try PowerShell then `netstat -rn`, `ipconfig /all`, `arp -a`; verify the existing collector tests still pass
- [x] 2.2 Add collector tests proving successful fallback yields data with no note and the expected command sequence
- [x] 2.3 Update the double-failure collector test to assert the combined note message and that other sections are still collected; verify with `python -m pytest tests/infrastructure/test_system_collector.py`

## 3. Documentation

- [x] 3.1 Update `docs/adr/0002-psutil-and-os-adapters.md` with the legacy fallback commands and verify the README still matches the described behavior
- [x] 3.2 Run the full test suite (coverage 100%) via `.venv/bin/python -m pytest -q`

## Workflow follow-up

- Sync the spec delta into `openspec/specs/network-inventory/spec.md` and archive the change after verification.

# Glossary

- **Snapshot** — a point-in-time, read-only picture of the machine's network state: host
  information, interfaces, routes, DNS configuration, active connections, listening
  sockets, neighbours, current Wi-Fi links, and traffic counters. _Avoid_: scan, dump,
  capture.
- **Collection result** — a snapshot together with the collection notes produced while
  gathering it.
- **Collection note** — a record that one section of a snapshot could not be fully
  collected, naming the section and the reason. A note never replaces the rest of the
  snapshot.
- **Interface** — a network interface of the host, identified by its name, with its MAC
  address, MTU, state, speed, duplex, flags, and assigned addresses.
- **Address** — an IPv4 or IPv6 address assigned to an interface, with its netmask,
  broadcast address when present, and prefix length.
- **Route** — an entry in the routing table: destination, gateway, interface, metric,
  flags, and address family.
- **DNS configuration** — the configured DNS servers and search domains.
- **Connection** — an active transport-layer connection: protocol, local endpoint,
  optional remote endpoint, state, and the owning process when known.
- **Listening socket** — a socket that waits for incoming traffic rather than having a
  remote peer, such as a TCP socket in LISTEN state or a bound UDP socket.
- **Endpoint** — an address and port pair. IPv6 endpoints are written in brackets.
- **Neighbor** — an entry in the ARP/neighbour table mapping an address to a MAC address
  on an interface.
- **Wi-Fi link** — the current association of a wireless interface: SSID, signal
  percentage when available, and BSSID. It is not a scan of nearby networks.
- **Traffic counters** — per-interface counts of bytes, packets, errors, and drops.
- **Report** — the plain-text rendering of one snapshot and its collection notes,
  written as a UTF-8 file with LF line endings. _Avoid_: export file, log.
- **Refresh** — a user action that collects a new snapshot in the background and
  replaces the displayed one.
- **Update check** — a query of the project's public release metadata to learn whether a
  newer version exists. It sends no user data. _Avoid_: update, upgrade.
- **Automatic update check** — the check performed shortly after startup when the
  preference allows it; its failures are silent.
- **Manual update check** — a check started from the Help menu regardless of the
  preference; its failures and "no update" results are shown.
- **Release** — a published version of the application identified by a tag such as
  `v0.1.0`.
- **Release asset** — a downloadable file attached to a release. The update prompt points
  at the asset for the running platform, falling back to the release page when absent.
- **Platform target** — the operating-system family a download is intended for: Windows,
  macOS, or Linux.
- **Package kind** — on Linux, the installer family of the running distribution: `deb`
  or `rpm`. It is not defined for Windows or macOS.
- **Settings** — the two preferences persisted between launches: interface language and
  whether automatic update checks are enabled.
- **Interface language** — the language of the text the user sees: menus, labels,
  buttons, statuses, dialogs, and column headings. It is not the OS locale.
- **Source language** — English. It is the fallback for message IDs and the language of
  code, OpenSpec artifacts, the glossary, ADRs, and the README.
- **Installer** — the operating-system package a release publishes: `.deb`, `.rpm`,
  Windows setup executable, or macOS disk image.

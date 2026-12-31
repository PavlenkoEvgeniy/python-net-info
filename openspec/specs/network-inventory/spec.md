# network-inventory Specification

## Purpose

Defines what network state the application collects, how partial failures are surfaced,
and how the snapshot is presented in the window.

## Requirements

### Requirement: Snapshot covers the machine network state

The application SHALL collect a point-in-time snapshot containing host name, operating
system name and version, capture time, network interfaces (name, MAC, MTU, up/running
state, speed, duplex, flags, IPv4 and IPv6 addresses with netmask/broadcast/prefix),
routes, DNS servers and search domains, active connections (protocol, local and remote
endpoints, state, PID, process name), listening sockets, ARP/neighbour entries, current
Wi-Fi link when available, and per-interface traffic counters.

#### Scenario: Interfaces and addresses
- **WHEN** an interface has both IPv4 and IPv6 addresses
- **THEN** the snapshot exposes both with their masks and the interface MAC, MTU, and state

#### Scenario: Active and listening sockets
- **WHEN** a TCP socket is in LISTEN state
- **THEN** it appears in listening sockets, not in active connections

#### Scenario: UDP bound socket
- **WHEN** a UDP socket has no remote peer
- **THEN** it appears in listening sockets

### Requirement: Collection degrades gracefully

A failure in one section SHALL NOT abort the snapshot. The application SHALL record a
collection note naming the section and the reason, and SHALL leave that section empty.

#### Scenario: Access denied for connections
- **WHEN** querying socket information raises an access error
- **THEN** the snapshot still contains interfaces and other sections, and a note mentions
  the connections section

#### Scenario: Optional Wi-Fi unavailable
- **WHEN** no Wi-Fi tool is present or the machine is not connected to Wi-Fi
- **THEN** the snapshot has no Wi-Fi links and collection succeeds without an error note

### Requirement: Refresh runs off the UI thread

The window SHALL show a snapshot after startup and SHALL offer a Refresh action (button
or F5) that collects a fresh snapshot in a background thread. Results SHALL reach the UI
through a queue polled on the main thread; worker threads SHALL NOT touch Tk widgets.

#### Scenario: Manual refresh
- **WHEN** the user activates Refresh
- **THEN** collection starts in the background and the UI remains responsive until the
  new snapshot replaces the displayed data

### Requirement: Snapshot is presented in tabs

The main window SHALL present a Summary tab and tabs for Interfaces, Connections,
Listening, Routes, DNS, Neighbors, Wi-Fi, and Traffic. Tables SHALL be sortable by
clicking a column heading, and the status bar SHALL show collection state and counts.

#### Scenario: Summary lists host and notes
- **WHEN** a snapshot with collection notes is rendered
- **THEN** the Summary tab shows host/OS/capture time, counts, and each note

#### Scenario: Sorting a table
- **WHEN** the user clicks a column heading
- **THEN** rows are ordered by that column, toggling direction on repeated clicks

### Requirement: Collection is read-only and unprivileged

The application SHALL NOT change network configuration, SHALL NOT request elevation, and
SHALL NOT make outbound network requests during snapshot collection.

#### Scenario: Normal launch
- **WHEN** the application collects a snapshot
- **THEN** it reads local OS data only and leaves configuration unchanged

### Requirement: Windows routes fall back to netstat

When the Windows PowerShell route query fails or its output cannot be parsed, the
application SHALL collect routes from `netstat -rn`, covering both the IPv4 and IPv6
route tables. A successful fallback SHALL NOT add a collection note.

#### Scenario: PowerShell unavailable for routes
- **WHEN** the `Get-NetRoute` PowerShell command fails on Windows
- **THEN** routes are parsed from `netstat -rn` output and no Routes note is recorded

#### Scenario: IPv4 and IPv6 netstat tables
- **WHEN** `netstat -rn` prints an IPv4 route table and an IPv6 route table
- **THEN** both tables appear in the snapshot with their address families

### Requirement: Windows DNS falls back to ipconfig

When the Windows PowerShell DNS query fails or its output cannot be parsed, the
application SHALL collect DNS servers and search domains from `ipconfig /all`,
recognizing English and Russian labels. A successful fallback SHALL NOT add a
collection note.

#### Scenario: PowerShell blocked for DNS
- **WHEN** the `Get-DnsClientServerAddress` PowerShell command fails on Windows
- **THEN** DNS servers and search domains are parsed from `ipconfig /all` and no DNS
  note is recorded

#### Scenario: Continuation DNS server lines
- **WHEN** `ipconfig /all` lists additional DNS server addresses on indented lines
  without labels
- **THEN** every address is included in the DNS servers

#### Scenario: Russian ipconfig labels
- **WHEN** `ipconfig /all` uses Russian labels such as `DNS-серверы` and
  `DNS-суффикс`
- **THEN** servers and search domains are still recognized

### Requirement: Windows neighbors fall back to arp

When the Windows PowerShell neighbor query fails or its output cannot be parsed, the
application SHALL collect neighbors from `arp -a`, recognizing English and Russian
headers. A successful fallback SHALL NOT add a collection note.

#### Scenario: PowerShell blocked for neighbors
- **WHEN** the `Get-NetNeighbor` PowerShell command fails on Windows
- **THEN** neighbors are parsed from `arp -a` output and no Neighbors note is recorded

#### Scenario: Multiple interfaces in arp output
- **WHEN** `arp -a` contains entries under several interface headers
- **THEN** each neighbor carries the interface address from its section header

### Requirement: Double failure is reported in one note

When both the PowerShell command and its legacy fallback fail, the section SHALL stay
empty and the single collection note SHALL name the section and include both failure
reasons. Other sections SHALL still be collected.

#### Scenario: Both commands fail
- **WHEN** PowerShell and the fallback command both fail for a Windows section
- **THEN** the snapshot contains the other sections and one note for that section
  mentioning both failures

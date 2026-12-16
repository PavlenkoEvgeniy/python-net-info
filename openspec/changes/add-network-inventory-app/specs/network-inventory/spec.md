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

# Spec Delta

## ADDED Requirements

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

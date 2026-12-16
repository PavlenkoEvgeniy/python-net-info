# update-check Specification

## Purpose

Defines how the application learns about newer releases without blocking the UI or
sending personal data, and how it points each platform at the right download.

## Requirements

### Requirement: Automatic check follows a persisted preference

The application SHALL check for a newer release shortly after startup when the automatic
check preference is enabled. The preference SHALL default to enabled, SHALL be stored in
the user's platform configuration directory, and SHALL survive a restart.

#### Scenario: First launch
- **WHEN** the application starts with no saved preference
- **THEN** automatic update checking is enabled

#### Scenario: Disabled preference
- **WHEN** the user turns automatic checking off and restarts
- **THEN** no automatic check runs after startup

#### Scenario: Preference is saved
- **WHEN** the user toggles automatic checking
- **THEN** the new value is written to the settings file

### Requirement: Manual check is always available

Help → Check for Updates… SHALL run a check on demand, even when automatic checking is
disabled. Manual failures and "no update" results SHALL be reported; automatic failures
SHALL be silent.

#### Scenario: Manual check with automatic disabled
- **WHEN** automatic checking is off and the user chooses Check for Updates…
- **THEN** a check is performed and its outcome is shown

#### Scenario: Automatic network failure
- **WHEN** the startup check fails due to a network error
- **THEN** no dialog is shown

### Requirement: Only public release metadata is read

The check SHALL request only `https://api.github.com/repos/PavlenkoEvgeniy/python-net-info/releases/latest`
with a generic user agent, a short timeout, and a response size cap. Network access SHALL
happen only while a check is running, never at import or startup before the scheduled
check.

#### Scenario: No check at import
- **WHEN** the application is imported
- **THEN** no network connection is opened

#### Scenario: HTTPS only
- **WHEN** a download link is opened
- **THEN** only an `https://` URL is passed to the browser; otherwise the release page is used

### Requirement: Only a strictly newer version is announced

The application SHALL compare dotted numeric versions and SHALL announce an update only
when the published version is strictly newer than the running version. Trailing zero
components SHALL NOT make a version newer.

#### Scenario: Newer release
- **WHEN** the running version is 0.1.0 and the release is v0.2.0
- **THEN** the update is announced

#### Scenario: Equal with trailing zero
- **WHEN** the running version is 0.1 and the release is v0.1.0
- **THEN** no update is announced

#### Scenario: Older release
- **WHEN** the running version is 0.1.0 and the release is v0.0.9
- **THEN** no update is announced

### Requirement: The update prompt links to the platform download

When a newer release exists, the application SHALL show the new version and offer to open
the download for the running platform: Linux `.deb` or `.rpm` by distribution, Windows
`setup`/`.msi`, or macOS `.dmg`/`.pkg`. When no matching asset exists, it SHALL fall back
to the release page.

#### Scenario: Linux distribution preference
- **WHEN** the running system is Debian-based and the release has both `.deb` and `.rpm`
- **THEN** the `.deb` asset is selected

#### Scenario: Missing platform asset
- **WHEN** the release has no asset for the running platform
- **THEN** the release page URL is offered

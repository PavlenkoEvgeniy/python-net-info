# application-shell Specification

## Purpose

Defines the main window chrome, menus, interface languages, settings, and the About
dialog.

## Requirements

### Requirement: Main window offers the core actions

The window SHALL have a menu bar with File (Save as TXT…, Language, Exit), View
(Refresh), and Help (Check for Updates…, Check for Updates Automatically, About), a
toolbar with Refresh and Save as TXT, a tabbed content area, and a status bar.

#### Scenario: Save is unavailable before a snapshot
- **WHEN** the window opens and no snapshot has been collected yet
- **THEN** saving is disabled until the first snapshot arrives

#### Scenario: Window icon
- **WHEN** the window opens
- **THEN** it shows the bundled Net Info icon

### Requirement: About dialog mirrors the sibling product

Help → About SHALL open a modal dialog centered over the main window showing the
bundled 96 px icon derived from the application artwork, product name, version, MIT
license, copyright, author, email, a short description, and a Close button. The window
title SHALL come from the localized `about.title` template formatted with the
configured product name.

#### Scenario: About content
- **WHEN** the user opens About
- **THEN** the dialog shows `Net Info`, the package version, license, author, and email

#### Scenario: About window title
- **WHEN** the user opens About
- **THEN** the window title is the localized template with `Net Info` substituted

#### Scenario: About icon
- **WHEN** the user opens About
- **THEN** the dialog shows the 96 px bundled icon without loading Pillow

#### Scenario: About centers over the parent
- **WHEN** the user opens About while the main window is at any screen position
- **THEN** the dialog is centered over the main window and its client area is aligned
  with its requested size

#### Scenario: Labels blend into the dialog background
- **WHEN** the dialog is built under the ttk `clam` theme
- **THEN** the icon, product name, and description labels use the ttk frame background
  colour, with no grey rectangles behind them

### Requirement: Message dialogs show an icon and message

Message dialogs SHALL present an error, warning, or info icon next to the message text
and an OK button, centered over the parent window.

#### Scenario: Message content
- **WHEN** a message dialog is shown
- **THEN** the icon, message text, and OK button are visible and OK closes the dialog

#### Scenario: Icon label background
- **WHEN** a message dialog is shown under the ttk `clam` theme
- **THEN** the icon label uses the ttk frame background colour

### Requirement: Interface language is English or Russian

All user-visible strings SHALL come from a translation catalog. The application SHALL
support `en` and `ru`, choose the OS locale on first launch, and let the user select a
language in File → Language; the choice SHALL apply after restart and persist in
settings. Missing catalog keys SHALL fall back to English, then to the key itself.

#### Scenario: Russian locale first launch
- **WHEN** no language is saved and the OS locale is `ru_RU.UTF-8`
- **THEN** the interface uses Russian

#### Scenario: Unknown locale
- **WHEN** no language is saved and the OS locale is unsupported
- **THEN** the interface uses English

#### Scenario: Language switch
- **WHEN** the user selects Русский
- **THEN** the preference is saved and a message states the change applies after restart

### Requirement: Settings live in the platform config directory

The settings file SHALL be `settings.json` under `~/.config/net-info/` on Linux,
`%APPDATA%\net-info\` on Windows, or `~/Library/Application Support/net-info/` on macOS.
It SHALL store `language` and `check_updates`; corrupt files and invalid fields SHALL
fall back to defaults; writes SHALL be atomic.

#### Scenario: Corrupt settings file
- **WHEN** the settings file contains invalid JSON
- **THEN** defaults are used and the application starts normally

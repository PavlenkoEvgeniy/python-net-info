## MODIFIED Requirements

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

## ADDED Requirements

### Requirement: Message dialogs show an icon and message

Message dialogs SHALL present an error, warning, or info icon next to the message text
and an OK button, centered over the parent window.

#### Scenario: Message content
- **WHEN** a message dialog is shown
- **THEN** the icon, message text, and OK button are visible and OK closes the dialog

#### Scenario: Icon label background
- **WHEN** a message dialog is shown under the ttk `clam` theme
- **THEN** the icon label uses the ttk frame background colour

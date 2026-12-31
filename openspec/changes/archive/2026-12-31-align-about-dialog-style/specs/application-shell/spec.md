# Spec Delta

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

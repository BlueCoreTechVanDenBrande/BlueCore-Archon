<p align="center">
  <img src="assets/archon.svg" width="120" alt="BlueCore Archon">
</p>

<h1 align="center">BlueCore Archon</h1>

<p align="center">
  <strong>DEFINE. CONTROL. EXECUTE.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/version-1.1.0-blue">
  <img src="https://img.shields.io/badge/platform-Linux-blue">
  <img src="https://img.shields.io/badge/Python-PyQt6-blue">
  <img src="https://img.shields.io/badge/tests-852_passed-brightgreen">
  <img src="https://img.shields.io/badge/license-MIT-green">
</p>

## Overview

BlueCore Archon is a graphical Linux command manager
developed by BlueCore Tech.

Organize terminal commands into reusable profiles,
configure parameters, create customizable command buttons
and manage independent terminal sessions from one interface.

## Screenshots

### Main interface

![BlueCore Archon](screenshots/01-main-interface.png)

### Command management and customization

| Command list | Button view |
| --- | --- |
| ![Command list](screenshots/02-command-list.png) | ![Button view](screenshots/03-button-view.png) |

| Custom colors and icons | Advanced variables |
| --- | --- |
| ![Customization](screenshots/04-custom-colors-icons.png) | ![Variables](screenshots/05-command-variables.png) |

### Workflows and libraries

| Maintenance workflows | Library import |
| --- | --- |
| ![Workflows](screenshots/06-maintenance-workflows.png) | ![Library import](screenshots/07-library-import.png) |

### Additional features

| Execution history | Keyboard shortcuts |
| --- | --- |
| ![History](screenshots/08-execution-history.png) | ![Shortcuts](screenshots/09-keyboard-shortcuts.png) |

### About BlueCore Archon

![About Archon](screenshots/10-about-archon.png)

## Features

- Profile and command management
- Collapsible profile categories
- Customizable command buttons
- Custom colors and icons
- Favorites and search
- Seven configurable variable types
- Persistent variable configuration
- Quick command bar
- Live terminal output
- Eight independent terminal sessions
- Process monitoring and termination
- Persistent execution history
- External terminal integration
- TXT and HTML output export
- Saved local system-information workflows
- Custom keyboard shortcuts
- JSON profile import and export
- Desktop integration

## Requirements

- Linux
- Python 3
- PyQt6

Individual commands require their corresponding
system applications.

## Installation

On Kali Linux and Debian-based distributions:

    sudo apt install python3 python3-pyqt6

Download or clone this repository and enter its directory.

## Launch

    python3 BlueCore_Archon.py

## Regression testing

    QT_QPA_PLATFORM=offscreen python3 -m unittest discover -s tests -v

Version 1.1.0 completed 852 regression tests with zero
failures on Kali Linux.

## Profile portability

Profiles can be exported and imported using JSON schema
version 1.

Exports support command definitions, favorites, appearance,
category assignments and advanced variable configuration.

Review imported commands before executing them.

## Included command libraries

BlueCore Archon includes seven optional JSON profile libraries
for Linux and Kali Linux users.

The libraries contain reusable command profiles, local utility
commands, package information and tool documentation.

| Library | Profiles | Commands |
| --- | ---: | ---: |
| [BlueCore_Archon_Kali_Library.json](ArchonLibrary/BlueCore_Archon_Kali_Library.json) | 52 | 142 |
| [BlueCore_Archon_Kali_Library_V2.json](ArchonLibrary/BlueCore_Archon_Kali_Library_V2.json) | 74 | 154 |
| [BlueCore_Archon_Kali_Library_V3.json](ArchonLibrary/BlueCore_Archon_Kali_Library_V3.json) | 66 | 130 |
| [BlueCore_Archon_Kali_Library_V4.json](ArchonLibrary/BlueCore_Archon_Kali_Library_V4.json) | 46 | 97 |
| [BlueCore_Archon_Kali_Library_V5.json](ArchonLibrary/BlueCore_Archon_Kali_Library_V5.json) | 54 | 110 |
| [BlueCore_Archon_Kali_Library_V6.json](ArchonLibrary/BlueCore_Archon_Kali_Library_V6.json) | 57 | 94 |
| [BlueCore_Archon_Kali_Library_V7.json](ArchonLibrary/BlueCore_Archon_Kali_Library_V7.json) | 373 | 1319 |

| **Total** | **722** | **2046** |

Totals represent entries across all seven library files.

### Importing a library

1. Launch BlueCore Archon.
2. Open the profile import dialog.
3. Select a JSON file from the ArchonLibrary directory.
4. Review the import preview.
5. Confirm the import.
6. Select an imported profile to view its commands.

The libraries are optional and are not automatically executed.

Some commands require additional system packages.
Review command definitions before running them.

The included Python generators allow users to regenerate
library files according to their installed software.

Use security-related tools only on systems you own or
have explicit authorization to test.

## Privacy

BlueCore Archon runs locally and does not require an online
account, API key or cloud service.

Personal profiles, execution history and runtime databases
are not included in this repository.

## Release

Current version: **1.1.0**

See [Release Notes](RELEASE_NOTES_1.1.0.md) for details.

## Developer

**BlueCore Tech**

ENGINEERED FOR CONTROL.

## License

Released under the [MIT License](LICENSE).

Copyright (c) 2026 BlueCore Tech.

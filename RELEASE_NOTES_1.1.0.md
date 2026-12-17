# BlueCore Archon v1.1.0

Developed by BlueCore Tech.

DEFINE. CONTROL. EXECUTE.

## Overview

BlueCore Archon is a graphical Linux command and profile manager
for organizing and executing user-defined terminal commands.

## Features

- Profile and command management
- Collapsible profile categories
- Automatic and manual category assignment
- List and customizable button views
- Custom command colors and icons
- Profile and command searching
- Favorites
- Configurable working directories
- Live terminal output
- Process status and execution duration
- Persistent execution history
- Process stop and force-stop controls
- External terminal integration
- Seven configurable variable types
- Persistent per-command variable configuration
- Quick command bar
- TXT and HTML terminal output export
- Up to eight independent terminal sessions
- Saved local system-information workflows
- Workflow cancellation and stop-on-error controls
- Custom keyboard shortcuts
- JSON profile export and import
- Category assignment portability
- Advanced variable configuration portability
- Desktop and application menu integration

## New in v1.1.0

### Profile organization

Collapsible categories with persistent navigation state,
automatic categorization and manual profile assignment.

### Advanced variables

Text, File, Folder, Integer, Decimal, Dropdown and Boolean
variable types with persistent per-command configuration.

### Quick command bar

Execute individual commands without creating saved profiles.

### Terminal improvements

Independent terminal sessions, improved output space,
TXT and HTML export and a protected primary terminal.

### Workflows

Save and execute ordered local system-information checks
with progress reporting, cancellation and stop-on-error.

### Keyboard shortcuts

Configurable shortcuts for navigation, terminal output
management and workflow access.

### Portability

Optional category and advanced variable configuration
metadata in profile exports.

JSON schema version 1 remains supported.

## Requirements

- Linux
- Python 3
- PyQt6

External terminal integration requires a compatible
installed terminal emulator.

Individual commands require their corresponding applications.

## Launch

    python3 BlueCore_Archon.py

## Regression verification

    QT_QPA_PLATFORM=offscreen python3 -m unittest discover -s tests -v

Release regression target: 852 tests.

## Compatibility and limitations

- Existing profiles, commands and settings are preserved.
- Profile import does not execute imported commands.
- Imported commands should be reviewed before execution.
- Terminal sessions are not restored after restart.
- Workflows use predefined local system-information checks.
- Workflow output is separate from normal terminal history.
- Empty categories and category collapsed states are not
  included in profile exports.
- Entered variable values are not permanently stored as
  variable configuration.

## Developer

BlueCore Tech

ENGINEERED FOR CONTROL.

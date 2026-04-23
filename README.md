# FocusGuard

FocusGuard is a cross-platform productivity enforcer built in Python.

## Features

- Blocks configured desktop apps by process name.
- Blocks configured websites via OS hosts file management.
- Enforces schedule-based allow windows.
- Provides OS-native service adapters (Windows Service, systemd, launchd).
- Includes a PySide6 desktop UI for rule management and logs.

## Quick Start

1. Create and activate a Python 3.11+ virtual environment.
2. Install dependencies:
   - `pip install -r requirements.txt`
3. Initialize DB and run in foreground:
   - `python -m focusguard.cli run-once`
   - `python -m focusguard.cli run-loop`
4. Launch UI:
   - `python -m focusguard.ui.main`
5. Build executables:
   - Windows: `scripts\build_windows.bat`
   - Linux/macOS: `./scripts/build_unix.sh`

## Project Layout

- `src/focusguard/`: core package
- `tickets/`: execution checklists
- `md/`: architecture, security, and deployment docs
- `.cursor/rules/`: Cursor implementation rules
- `scripts/`: packaging/build scripts

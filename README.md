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
5. Build executables (see **Building** below).

## Building

**One-click (Windows):** In File Explorer, open the `focusguard` folder and double‑click `Build.bat`. A console window runs the build and waits for a keypress so you can read any errors.

**From Cursor/VS Code:** Run **Terminal → Run Build Task** (or `Ctrl+Shift+B`). A default build task is defined under `.vscode/tasks.json` whether you open the `BLOCKER` repo root or the `focusguard` folder alone.

**Manual (Windows):**

1. Install [Python 3.11+](https://www.python.org/downloads/) and ensure **Add python.exe to PATH** was selected during setup.
2. Open **Command Prompt** or **PowerShell**, `cd` to the `focusguard` folder (the one that contains `src` and `requirements.txt`).
3. Install build dependencies: `python -m pip install -r requirements.txt`
4. Run `scripts\build_windows.bat`, or double‑click `Build.bat` in this folder. The script switches to the project root automatically, so the current directory of your shell does not need to be `focusguard` as long as you start the `.bat` from its installed path.

Outputs: `dist\FocusGuardUI\FocusGuardUI.exe` and `dist\FocusGuardCLI\FocusGuardCLI.exe`. Optional: place `logo.png` next to `requirements.txt` to bundle a window icon.

**Linux/macOS:** From the `focusguard` directory, run `chmod +x scripts/build_unix.sh && ./scripts/build_unix.sh`.

## Project Layout

- `src/focusguard/`: core package
- `tickets/`: execution checklists
- `md/`: architecture, security, and deployment docs
- `.cursor/rules/`: Cursor implementation rules
- `scripts/`: packaging/build scripts

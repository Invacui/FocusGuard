# Packaging Guide (PyInstaller)

## Goal

Create distributable executables for:

- `FocusGuardUI` (PySide6 desktop app)
- `FocusGuardCLI` (service and enforcement CLI)

## Prerequisites

1. Install dependencies:
   - `python -m pip install -r requirements.txt`
2. Build on the same target OS you want to distribute for.

## Windows Build

Run:

- `scripts\\build_windows.bat`

Output folders:

- `dist\\FocusGuardUI`
- `dist\\FocusGuardCLI`

## Linux/macOS Build

Run:

- `chmod +x scripts/build_unix.sh`
- `./scripts/build_unix.sh`

Output folders:

- `dist/FocusGuardUI`
- `dist/FocusGuardCLI`

## Post-build Steps

1. Copy `.env.example` to deployment location and customize values.
2. Ensure service commands run with required privileges.
3. Run smoke tests:
   - `FocusGuardCLI run-once`
   - Start `FocusGuardUI` and verify DB read/write operations.

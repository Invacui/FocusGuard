# FocusGuard Recovery, PAT, and Uninstall

This document explains how to **stop FocusGuard**, **recover when you forgot the PAT key**, and **fully uninstall/reset** the application.

## What is the PAT key?

- FocusGuard generates a **PAT key** only when you **start the service** (Start Blocking).
- The PAT key is required to **stop the service** (Stop Blocking).
- The app shows the PAT once and stores only a **non-reversible hash** in the database.

## If you forgot the PAT key (how to stop)

Because the PAT is not stored in plaintext, it **cannot be recovered** from the database.

Use one of these recovery methods:

### Option A — Use the uninstall/reset command (recommended)

This will **stop enforcement**, remove FocusGuard’s managed `hosts` block, and delete all FocusGuard data (rules, schedules, user/password, PAT hash).

- Run from an elevated terminal (Administrator):

  - `python -m focusguard.cli uninstall --password "<FOCUSGUARD_DISABLE_PASSWORD>"`

After this, you can re-install / reconfigure FocusGuard and create a new login + new PAT.

### Option B — Use the disable password to stop the native service

If you installed FocusGuard as a native service (Windows `sc`, Linux `systemd`, macOS `launchd`), you can stop it with the disable password:

- `python -m focusguard.cli service-stop --password "<FOCUSGUARD_DISABLE_PASSWORD>"`

Then re-run FocusGuard UI as Administrator to reconfigure.

## Reset everything (factory reset)

Use uninstall:

- `python -m focusguard.cli uninstall --password "<FOCUSGUARD_DISABLE_PASSWORD>"`

This performs:

- Removes the FocusGuard managed `hosts` block
- Deletes the SQLite database file
- Clears PAT state
- Clears user login state (username/password)

## Uninstall notes (Windows)

If you installed a Windows service via `sc create`:

- Stopping the service:
  - `python -m focusguard.cli service-stop --password "<FOCUSGUARD_DISABLE_PASSWORD>"`
- Optional removal (manual):
  - `sc delete focusguard`

FocusGuard’s `uninstall` command does **not** delete the Windows service entry yet unless you run it from an elevated shell and explicitly delete the service.


# FocusGuard Security and Tamper Strategy

## Disable Protection

- Stopping service via CLI requires `--password`.
- Password is read from `FOCUSGUARD_DISABLE_PASSWORD`.

## Logging

- Tamper-relevant actions are written to the `logs` table.
- Service failures and hosts update issues are logged for review.

## Watchdog Strategy

- Native service managers (`sc`, `systemd`, `launchd`) provide auto-restart.
- Optional secondary watchdog process can be added in future hardening.

"""CLI entry points for FocusGuard."""

from __future__ import annotations

import argparse
from pathlib import Path

from focusguard.config import load_config
from focusguard.db.repository import FocusRepository
from focusguard.os_adapters.linux_systemd import run_systemctl, write_unit_file
from focusguard.os_adapters.macos_launchd import run_launchctl, write_plist
from focusguard.os_adapters.platform_detector import detect_platform
from focusguard.paths import resolve_schema_path
from focusguard.os_adapters.windows_service import (
    install_service,
    start_service,
    status_service,
    stop_service,
)
from focusguard.service.engine import FocusGuardEngine
from focusguard.blocking.hosts_blocker import apply_hosts_block

SERVICE_NAME = "focusguard"


# Build repository and service engine dependencies.
def build_engine() -> FocusGuardEngine:
    """Create a configured engine instance."""
    cfg = load_config()
    schema_path = resolve_schema_path()
    repo = FocusRepository(cfg.db_path, schema_path)
    return FocusGuardEngine(repo, cfg.loop_seconds)


# Validate disable operation password and raise on mismatch.
def assert_disable_password(provided: str) -> None:
    """Check password required for destructive service operations."""
    expected = load_config().disable_password
    if provided != expected:
        raise PermissionError("Invalid password for disable operation.")


# Handle OS-specific service install action.
def install_native_service(entry_cmd: str) -> str:
    """Install native service integration for current platform."""
    os_name = detect_platform()
    if os_name == "windows":
        install_service(SERVICE_NAME, entry_cmd)
        return "Installed Windows service."
    if os_name == "linux":
        path = write_unit_file(SERVICE_NAME, entry_cmd, Path("/etc/systemd/system"))
        run_systemctl("daemon-reload")
        run_systemctl("enable", f"{SERVICE_NAME}.service")
        return f"Installed systemd unit: {path}"
    path = write_plist(f"com.focusguard.{SERVICE_NAME}", entry_cmd, Path.home() / "Library/LaunchAgents")
    run_launchctl("load", str(path))
    return f"Installed launchd plist: {path}"


# Handle OS-specific service start action.
def start_native_service() -> str:
    """Start native service for current platform."""
    os_name = detect_platform()
    if os_name == "windows":
        start_service(SERVICE_NAME)
    elif os_name == "linux":
        run_systemctl("start", f"{SERVICE_NAME}.service")
    else:
        run_launchctl("start", f"com.focusguard.{SERVICE_NAME}")
    return "Service start requested."


# Handle OS-specific service stop action.
def stop_native_service(password: str) -> str:
    """Stop native service using password-gated flow."""
    assert_disable_password(password)
    os_name = detect_platform()
    if os_name == "windows":
        stop_service(SERVICE_NAME)
    elif os_name == "linux":
        run_systemctl("stop", f"{SERVICE_NAME}.service")
    else:
        run_launchctl("stop", f"com.focusguard.{SERVICE_NAME}")
    return "Service stop requested."


# Handle OS-specific service status action.
def status_native_service() -> str:
    """Query native service status for current platform."""
    os_name = detect_platform()
    if os_name == "windows":
        return status_service(SERVICE_NAME)
    if os_name == "linux":
        return f"Use: systemctl status {SERVICE_NAME}.service"
    return f"Use: launchctl print gui/$(id -u)/com.focusguard.{SERVICE_NAME}"


# Parse CLI arguments and execute command.
def main() -> None:
    """Run CLI command dispatcher."""
    parser = argparse.ArgumentParser(description="FocusGuard CLI")
    parser.add_argument(
        "command",
        choices=[
            "run-once",
            "run-loop",
            "service-install",
            "service-start",
            "service-stop",
            "service-status",
            "uninstall",
        ],
    )
    parser.add_argument("--entry-cmd", default="python -m focusguard.cli run-loop")
    parser.add_argument("--password", default="")
    args = parser.parse_args()

    engine = build_engine()
    if args.command == "run-once":
        engine.run_once()
        print("Executed one policy cycle.")
    elif args.command == "run-loop":
        engine.run_loop()
    elif args.command == "service-install":
        print(install_native_service(args.entry_cmd))
    elif args.command == "service-start":
        print(start_native_service())
    elif args.command == "service-stop":
        print(stop_native_service(args.password))
    elif args.command == "service-status":
        print(status_native_service())
    elif args.command == "uninstall":
        assert_disable_password(args.password)
        cfg = load_config()
        schema_path = resolve_schema_path()
        repo = FocusRepository(cfg.db_path, schema_path)
        # Remove hosts block first.
        try:
            apply_hosts_block([])
        except Exception as exc:  # noqa: BLE001
            repo.log_event(f"Uninstall hosts cleanup failed: {exc}")
        # Wipe DB tables, then remove DB file.
        try:
            repo.wipe_all()
        except Exception as exc:  # noqa: BLE001
            print(f"Warning: DB wipe failed: {exc}")
        try:
            if cfg.db_path.exists():
                cfg.db_path.unlink()
        except Exception as exc:  # noqa: BLE001
            print(f"Warning: DB delete failed: {exc}")
        print("Uninstall complete (rules/users/PAT removed).")


if __name__ == "__main__":
    main()

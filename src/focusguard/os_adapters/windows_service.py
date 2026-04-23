"""Windows Service helper commands."""

from __future__ import annotations

import subprocess


# Install Windows service using sc command wrapper.
def install_service(service_name: str, python_entry: str) -> None:
    """Create a Windows service for FocusGuard."""
    subprocess.run(
        ["sc", "create", service_name, "binPath=", python_entry, "start=", "auto"],
        check=True,
    )


# Start existing Windows service.
def start_service(service_name: str) -> None:
    """Start the Windows service."""
    subprocess.run(["sc", "start", service_name], check=True)


# Stop existing Windows service.
def stop_service(service_name: str) -> None:
    """Stop the Windows service."""
    subprocess.run(["sc", "stop", service_name], check=True)


# Query existing Windows service status.
def status_service(service_name: str) -> str:
    """Return textual status from SC query output."""
    output = subprocess.check_output(["sc", "query", service_name], text=True)
    return output

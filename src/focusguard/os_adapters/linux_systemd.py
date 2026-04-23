"""systemd service helper utilities."""

from __future__ import annotations

import subprocess
from pathlib import Path


# Build systemd unit file content for FocusGuard.
def build_unit(service_name: str, python_entry: str) -> str:
    """Return systemd unit file content."""
    return f"""[Unit]
Description=FocusGuard Service
After=network.target

[Service]
Type=simple
ExecStart={python_entry}
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
"""


# Write unit file to disk.
def write_unit_file(service_name: str, python_entry: str, unit_dir: Path) -> Path:
    """Write systemd unit definition and return path."""
    unit_dir.mkdir(parents=True, exist_ok=True)
    unit_path = unit_dir / f"{service_name}.service"
    unit_path.write_text(build_unit(service_name, python_entry), encoding="utf-8")
    return unit_path


# Run systemctl command wrapper.
def run_systemctl(*args: str) -> None:
    """Execute systemctl with provided subcommand arguments."""
    subprocess.run(["systemctl", *args], check=True)

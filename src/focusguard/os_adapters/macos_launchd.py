"""launchd service helper utilities."""

from __future__ import annotations

import subprocess
from pathlib import Path


# Build launchd plist for FocusGuard daemon.
def build_plist(label: str, python_entry: str) -> str:
    """Return launchd plist content."""
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>{label}</string>
  <key>ProgramArguments</key>
  <array><string>{python_entry}</string></array>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
</dict>
</plist>
"""


# Write plist file to destination.
def write_plist(label: str, python_entry: str, plist_dir: Path) -> Path:
    """Write launchd plist and return resulting path."""
    plist_dir.mkdir(parents=True, exist_ok=True)
    path = plist_dir / f"{label}.plist"
    path.write_text(build_plist(label, python_entry), encoding="utf-8")
    return path


# Run launchctl command wrapper.
def run_launchctl(*args: str) -> None:
    """Execute launchctl with provided arguments."""
    subprocess.run(["launchctl", *args], check=True)

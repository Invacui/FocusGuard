"""Platform detection and adapter selection."""

from __future__ import annotations

import platform


# Return normalized platform name for adapter routing.
def detect_platform() -> str:
    """Return one of: windows, linux, macos."""
    os_name = platform.system().lower()
    if os_name == "darwin":
        return "macos"
    if os_name == "windows":
        return "windows"
    if os_name == "linux":
        return "linux"
    raise RuntimeError(f"Unsupported platform: {os_name}")

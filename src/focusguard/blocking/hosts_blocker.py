"""Hosts file management for domain blocking."""

from __future__ import annotations

import os
import platform
from pathlib import Path

MARKER_START = "# focusguard-start"
MARKER_END = "# focusguard-end"


# Resolve hosts file path based on current platform.
def resolve_hosts_path() -> Path:
    """Return hosts path for Windows, Linux, or macOS."""
    os_name = platform.system().lower()
    if os_name == "windows":
        return Path(r"C:\Windows\System32\drivers\etc\hosts")
    return Path("/etc/hosts")


# Build managed hosts block that redirects blocked domains.
def build_hosts_block(domains: list[str]) -> str:
    """Build managed hosts file section for blocked domains."""
    lines = [MARKER_START]
    for domain in sorted({d.strip().lower() for d in domains if d.strip()}):
        lines.append(f"127.0.0.1 {domain}")
        lines.append(f"127.0.0.1 www.{domain}")
    lines.append(MARKER_END)
    return "\n".join(lines) + "\n"


# Merge managed block into existing hosts content.
def merge_managed_block(existing_content: str, domains: list[str]) -> str:
    """Replace old FocusGuard block with a newly generated one."""
    domains_clean = [d for d in domains if d.strip()]
    start_idx = existing_content.find(MARKER_START)
    end_idx = existing_content.find(MARKER_END)
    cleaned = existing_content

    if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
        cleaned = (
            existing_content[:start_idx]
            + existing_content[end_idx + len(MARKER_END) :]
        ).rstrip() + "\n"

    if not domains_clean:
        return cleaned.rstrip() + "\n"
    block = build_hosts_block(domains_clean)
    return cleaned + "\n" + block


# Apply managed hosts block using backup and atomic replacement.
def apply_hosts_block(domains: list[str], hosts_path: Path | None = None) -> None:
    """Write domain blocking rules to hosts file with backup safeguards."""
    hosts_path = hosts_path or resolve_hosts_path()
    backup_path = hosts_path.with_suffix(".focusguard.bak")
    tmp_path = hosts_path.with_suffix(".focusguard.tmp")

    existing = hosts_path.read_text(encoding="utf-8", errors="ignore")
    merged = merge_managed_block(existing, domains)
    if merged == existing:
        return
    backup_path.write_text(existing, encoding="utf-8")
    tmp_path.write_text(merged, encoding="utf-8")
    try:
        tmp_path.replace(hosts_path)
    except PermissionError:
        # On Windows, replacing hosts can fail without delete/rename permission
        # even when write permission is available. Fall back to in-place overwrite.
        if platform.system().lower() != "windows":
            raise
        with hosts_path.open("w", encoding="utf-8", newline="\n") as handle:
            handle.write(merged)
            handle.flush()
            os.fsync(handle.fileno())
        if tmp_path.exists():
            tmp_path.unlink()

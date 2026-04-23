"""Path resolution helpers for source and bundled execution."""

from __future__ import annotations

import sys
from pathlib import Path


# Resolve schema.sql path for both source and PyInstaller builds.
def resolve_schema_path() -> Path:
    """Return best-available path to database schema file."""
    candidates: list[Path] = []

    # Prefer PyInstaller extraction directory when available.
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        candidates.append(Path(meipass) / "focusguard" / "db" / "schema.sql")
        candidates.append(Path(meipass) / "db" / "schema.sql")

    # Source and editable install paths.
    here = Path(__file__).resolve().parent
    candidates.append(here / "db" / "schema.sql")
    candidates.append(here.parent / "focusguard" / "db" / "schema.sql")

    for candidate in candidates:
        if candidate.exists():
            return candidate

    raise FileNotFoundError(
        "Could not locate schema.sql. Checked: "
        + ", ".join(str(path) for path in candidates)
    )


# Resolve logo asset path for both source and packaged app.
def resolve_logo_path() -> Path | None:
    """Return the best available logo path or None if missing."""
    candidates: list[Path] = []
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        candidates.append(Path(meipass) / "focusguard" / "logo.png")
        candidates.append(Path(meipass) / "logo.png")

    project_root = Path(__file__).resolve().parents[2]
    candidates.append(project_root / "logo.png")
    candidates.append(project_root / "focusguard" / "logo.png")

    # Fallback to uploaded asset naming pattern if project logo is missing.
    assets_root = Path.home() / ".cursor" / "projects"
    if assets_root.exists():
        for hit in assets_root.rglob("*focusguard_logo*.png"):
            candidates.append(hit)
            break

    for candidate in candidates:
        if candidate.exists():
            return candidate
    return None

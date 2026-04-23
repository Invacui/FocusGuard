"""Process enforcement utilities."""

from __future__ import annotations

from dataclasses import dataclass

import psutil


@dataclass
class ProcessBlockResult:
    """Outcome summary for one process blocking cycle."""

    killed: list[str]
    failures: list[str]


# Kill matching blocked processes and report result.
def kill_blocked_processes(blocked_processes: list[str]) -> ProcessBlockResult:
    """Terminate running processes that match blocked names."""
    blocked_set = {item.lower() for item in blocked_processes}
    killed: list[str] = []
    failures: list[str] = []

    for proc in psutil.process_iter(["name", "pid"]):
        try:
            name = (proc.info.get("name") or "").lower()
            if name and name in blocked_set:
                proc.kill()
                killed.append(name)
        except (psutil.NoSuchProcess, psutil.AccessDenied) as exc:
            failures.append(str(exc))

    return ProcessBlockResult(killed=killed, failures=failures)

"""Core service orchestration loop."""

from __future__ import annotations

import time

import psutil

from focusguard.blocking.hosts_blocker import apply_hosts_block
from focusguard.blocking.process_blocker import kill_blocked_processes
from focusguard.db.repository import FocusRepository
from focusguard.logging.audit_logger import AuditLogger
from focusguard.scheduling.window_checker import is_in_block_window


class FocusGuardEngine:
    """Engine that enforces app and site blocking policy."""

    # Initialize core enforcement engine.
    def __init__(self, repository: FocusRepository, loop_seconds: int = 30) -> None:
        """Construct engine with repository and loop timing."""
        self.repository = repository
        self.loop_seconds = loop_seconds
        self.logger = AuditLogger(repository)

    # Execute one enforcement iteration.
    def run_once(self) -> None:
        """Run a single policy evaluation and enforcement cycle."""
        rules = self.repository.get_block_schedules()
        should_block = is_in_block_window(rules)
        if not should_block:
            self.logger.info("Outside configured block schedule; enforcement skipped.")
            return

        # Snapshot some running processes for AI Guard history (best-effort).
        try:
            seen: set[str] = set()
            for proc in psutil.process_iter(["name", "pid"]):
                name = (proc.info.get("name") or "").strip()
                if not name:
                    continue
                key = name.lower()
                if key in seen:
                    continue
                seen.add(key)
                self.repository.append_process_history(name, int(proc.info.get("pid") or 0) or None)
                if len(seen) >= 60:
                    break
        except Exception:  # noqa: BLE001
            pass

        apps = self.repository.get_active_apps()
        sites = self.repository.get_active_sites()

        # Enforce process policy first to stop active distractions quickly.
        proc_result = kill_blocked_processes(apps)
        if proc_result.killed:
            self.logger.warning(f"Killed blocked processes: {sorted(set(proc_result.killed))}")
        if proc_result.failures:
            self.logger.warning(f"Process kill failures: {proc_result.failures}")

        # Enforce site policy through managed hosts file block.
        try:
            apply_hosts_block(sites)
            self.logger.info(f"Updated hosts block with {len(sites)} domains.")
        except Exception as exc:  # noqa: BLE001
            self.logger.error(f"Hosts update failed: {exc}")

    # Run service loop forever.
    def run_loop(self) -> None:
        """Run enforcement continuously at configured interval."""
        self.logger.info("FocusGuard engine loop started.")
        while True:
            self.run_once()
            time.sleep(self.loop_seconds)

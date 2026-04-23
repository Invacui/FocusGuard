"""Schedule window evaluation helpers."""

from __future__ import annotations

from datetime import datetime, time


# Parse HH:MM formatted time string.
def parse_hhmm(value: str) -> time:
    """Convert HH:MM string into datetime.time."""
    hour, minute = value.split(":")
    return time(hour=int(hour), minute=int(minute))


# Check whether current time is inside any allowed schedule.
def is_in_allowed_window(
    schedules: list[tuple[int, str, str]], now: datetime | None = None
) -> bool:
    """Return true when now falls into any configured schedule window."""
    now = now or datetime.now()
    current_day = now.weekday()
    current_time = now.time()

    for day, start, end in schedules:
        if day != current_day:
            continue
        start_t = parse_hhmm(start)
        end_t = parse_hhmm(end)
        if start_t <= current_time <= end_t:
            return True
    return False


# Check whether current time is inside any configured block schedule rule.
def is_in_block_window(
    rules: list[dict[str, str | None]], now: datetime | None = None
) -> bool:
    """Return true when now matches any active block scheduler rule."""
    now = now or datetime.now()
    if not rules:
        return True

    for rule in rules:
        rule_type = (rule.get("rule_type") or "").lower()
        if rule_type == "everyday":
            start = rule.get("start_time")
            end = rule.get("end_time")
            if start and end and _is_in_time_window(now.time(), start, end):
                return True
        elif rule_type == "days":
            start = rule.get("start_time")
            end = rule.get("end_time")
            days_csv = rule.get("days_csv") or ""
            days = {int(x) for x in days_csv.split(",") if x.strip().isdigit()}
            if now.weekday() in days and start and end and _is_in_time_window(now.time(), start, end):
                return True
        elif rule_type == "datetime":
            start_dt = rule.get("start_datetime")
            end_dt = rule.get("end_datetime")
            if start_dt and end_dt:
                try:
                    start = datetime.fromisoformat(start_dt)
                    end = datetime.fromisoformat(end_dt)
                except ValueError:
                    continue
                if start <= now <= end:
                    return True
    return False


# Evaluate HH:MM window and support ranges crossing midnight.
def _is_in_time_window(current_time: time, start: str, end: str) -> bool:
    """Check if current time is inside HH:MM window."""
    start_t = parse_hhmm(start)
    end_t = parse_hhmm(end)
    if start_t <= end_t:
        return start_t <= current_time <= end_t
    return current_time >= start_t or current_time <= end_t

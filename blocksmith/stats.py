"""Learning statistics derived from the run history and recorded hint views."""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import progress_store

ACTIVE_GAP = timedelta(minutes=30)


def _when(text):
    try:
        return datetime.fromisoformat(text)
    except (TypeError, ValueError):
        return None


def record_hint(root: Path, stage: str, level: int, now: datetime | None = None):
    now = now or datetime.now(timezone.utc)
    return progress_store.append(root / ".blocksmith/hints.json",
                                 {"stage": stage, "category": "hint", "level": level,
                                  "time": now.isoformat()})


def learning_stats(root: Path, days: int = 14, now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    runs = progress_store.load(root / ".blocksmith/history.json")["runs"]
    hints = progress_store.load(root / ".blocksmith/hints.json")["runs"]
    start = (now - timedelta(days=days - 1)).date()
    per_day = Counter()
    by_stage: dict[str, list] = defaultdict(list)
    outcomes: dict[str, Counter] = defaultdict(Counter)
    for run in runs:
        when = _when(run.get("time"))
        if when is None:
            continue
        by_stage[run["stage"]].append(when)
        per_day[when.date()] += 1
        status = run.get("result", {}).get("status", "unknown")
        if status != "self-reported":
            outcomes[run.get("category", "?")][status] += 1
    activity = [{"date": (start + timedelta(days=i)).isoformat(),
                 "runs": per_day.get(start + timedelta(days=i), 0)} for i in range(days)]
    active_seconds = {}
    for stage, times in by_stage.items():
        times.sort()
        total = timedelta()
        for earlier, later in zip(times, times[1:]):
            gap = later - earlier
            if gap <= ACTIVE_GAP:
                total += gap
        active_seconds[stage] = int(total.total_seconds())
    pass_rate = {}
    for category, counter in outcomes.items():
        total = sum(counter.values())
        pass_rate[category] = {"passed": counter.get("passed", 0), "total": total,
                               "rate": round(counter.get("passed", 0) / total, 3) if total else None}
    hints_by_stage = Counter(h["stage"] for h in hints)
    return {
        "activity": activity,
        "pass_rate": pass_rate,
        "attempts_by_stage": {s: len(t) for s, t in by_stage.items()},
        "active_seconds_by_stage": active_seconds,
        "hints_by_stage": dict(hints_by_stage),
        "hints_total": sum(hints_by_stage.values()),
    }

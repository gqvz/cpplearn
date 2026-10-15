"""Versioned, append-only progress log with locked atomic writes.

Pure storage: callers supply the path and the item. Concurrent writers (CLI and web
server) serialize on an advisory lock so one cannot drop the other's run.
"""
from __future__ import annotations

import fcntl
import json
import os
from contextlib import contextmanager
from pathlib import Path

SCHEMA_VERSION = 2


def migrate(state: dict) -> dict:
    """Upgrade any older state in place; unknown newer versions are left untouched."""
    version = state.get("schema_version", 1)
    if version < 2:
        counts: dict[tuple, int] = {}
        for run in state.get("runs", []):
            key = (run.get("stage"), run.get("category"))
            counts[key] = counts.get(key, 0) + 1
            run.setdefault("attempt", counts[key])
        state["schema_version"] = 2
    return state


def load(path: Path) -> dict:
    empty = {"schema_version": SCHEMA_VERSION, "runs": []}
    if not path.exists():
        return empty
    try:
        state = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError):
        # Keep the unreadable file for inspection instead of silently losing progress.
        path.replace(path.with_suffix(".corrupt"))
        return empty
    if not isinstance(state, dict) or not isinstance(state.get("runs"), list):
        return empty
    return migrate(state)


@contextmanager
def _locked(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path.with_suffix(".lock"), "w") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(handle, fcntl.LOCK_UN)


def append(path: Path, item: dict) -> dict:
    """Append one run; returns the stored item (with its per-stage-category attempt number)."""
    with _locked(path):
        state = load(path)
        attempt = 1 + sum(1 for run in state["runs"]
                          if run.get("stage") == item.get("stage")
                          and run.get("category") == item.get("category"))
        stored = {**item, "attempt": attempt}
        state["runs"].append(stored)
        temporary = path.with_suffix(".tmp")
        temporary.write_text(json.dumps(state, indent=2) + "\n")
        os.replace(temporary, path)
    return stored

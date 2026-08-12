"""Planning and execution for numbered batch renames."""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path


class PlanError(ValueError):
    """Raised when a rename plan cannot be built or applied safely."""


@dataclass(frozen=True)
class RenameItem:
    """A single source-to-target rename."""

    source: Path
    target: Path


@dataclass(frozen=True)
class RenamePlan:
    """An ordered set of renames for one directory."""

    directory: Path
    items: tuple[RenameItem, ...]
    skipped: tuple[str, ...] = ()

    def __len__(self) -> int:
        return len(self.items)

    def preview(self) -> str:
        """Return a human-readable preview of the plan."""
        if not self.items:
            return "No files to rename."
        lines = [f"{item.source.name} -> {item.target.name}" for item in self.items]
        lines.append(f"{len(self.items)} file(s) planned.")
        return "\n".join(lines)


def _candidate_files(directory: Path, include_hidden: bool) -> list[Path]:
    if not directory.exists():
        raise PlanError(f"directory does not exist: {directory}")
    if not directory.is_dir():
        raise PlanError(f"not a directory: {directory}")
    files = [path for path in directory.iterdir() if path.is_file()]
    if not include_hidden:
        files = [path for path in files if not path.name.startswith(".")]
    return sorted(files, key=lambda path: path.name.lower())


def build_plan(
    directory: str | Path,
    prefix: str,
    start: int = 1,
    width: int = 4,
    include_hidden: bool = False,
) -> RenamePlan:
    """Build a plan that numbers files in case-insensitive name order."""
    if "/" in prefix or "\\" in prefix:
        raise PlanError("prefix must not contain path separators")
    if start < 0:
        raise PlanError("start must be zero or greater")
    if not 1 <= width <= 12:
        raise PlanError("width must be between 1 and 12")

    root = Path(directory)
    items: list[RenameItem] = []
    skipped: list[str] = []
    number = start

    for source in _candidate_files(root, include_hidden):
        target = root / f"{prefix}{number:0{width}d}{source.suffix}"
        if target == source:
            skipped.append(source.name)
            number += 1
            continue
        if target.exists():
            raise PlanError(f"target already exists: {target.name}")
        items.append(RenameItem(source=source, target=target))
        number += 1

    return RenamePlan(directory=root, items=tuple(items), skipped=tuple(skipped))


def _connect_journal(path: Path) -> sqlite3.Connection:
    connection = sqlite3.connect(path)
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS renames (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source TEXT NOT NULL,
            target TEXT NOT NULL,
            applied_at TEXT NOT NULL
        )
        """
    )
    connection.commit()
    return connection


def apply_plan(
    plan: RenamePlan,
    journal_path: str | Path | None = None,
) -> list[RenameItem]:
    """Apply a plan, rolling back completed renames if a later step fails."""
    applied: list[RenameItem] = []
    connection = _connect_journal(Path(journal_path)) if journal_path else None

    try:
        for item in plan.items:
            if item.target.exists():
                raise PlanError(f"target already exists: {item.target.name}")
            item.source.rename(item.target)
            applied.append(item)
            if connection is not None:
                connection.execute(
                    "INSERT INTO renames (source, target, applied_at) VALUES (?, ?, ?)",
                    (
                        str(item.source),
                        str(item.target),
                        datetime.now(timezone.utc).isoformat(timespec="seconds"),
                    ),
                )
                connection.commit()
    except Exception:
        for item in reversed(applied):
            try:
                if item.target.exists() and not item.source.exists():
                    item.target.rename(item.source)
            except OSError:
                continue
        raise
    finally:
        if connection is not None:
            connection.close()

    return applied

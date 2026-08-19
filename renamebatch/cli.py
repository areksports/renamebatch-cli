"""Command line entry point for renamebatch."""
from __future__ import annotations

import argparse
import sqlite3
import sys
from collections.abc import Sequence
from pathlib import Path

from .core import PlanError, apply_plan, build_plan


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="renamebatch",
        description="Preview or apply numbered batch renames.",
    )
    parser.add_argument("directory", type=Path)
    parser.add_argument("--prefix", required=True)
    parser.add_argument("--start", type=int, default=1)
    parser.add_argument("--width", type=int, default=4)
    parser.add_argument("--include-hidden", action="store_true")
    parser.add_argument(
        "--apply",
        action="store_true",
        help="perform the renames instead of only printing the plan",
    )
    parser.add_argument(
        "--journal",
        type=Path,
        help="SQLite file used to record applied renames",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        plan = build_plan(
            args.directory,
            args.prefix,
            start=args.start,
            width=args.width,
            include_hidden=args.include_hidden,
        )
        print(plan.preview())
        if plan.skipped:
            print(f"Skipped {len(plan.skipped)} file(s) already in place.")
        if not plan.items:
            return 0
        if not args.apply:
            print("Preview only. Re-run with --apply to rename.")
            return 0
        apply_plan(plan, args.journal)
    except (PlanError, OSError, sqlite3.Error) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    print(f"Renamed {len(plan.items)} file(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Validate release version; report manual Studio verification as advisory."""
from __future__ import annotations

import argparse
import re
from pathlib import Path

VERSION = re.compile(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)(?:-([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?")


def check(version: str, root: Path) -> tuple[bool, str]:
    match = VERSION.fullmatch(version)
    if not match:
        return False, "Invalid release version; expected a semantic version"
    results = root / "examples/studio-compatibility/manual-studio-results.md"
    try:
        statuses = re.findall(r"^\s*\*\*Status:\*\*\s*(\S+)\s*$", results.read_text(encoding="utf-8"), re.MULTILINE)
    except OSError:
        return True, "WARNING: Manual BrickLink Studio verification results missing"
    if statuses != ["pass"]:
        return True, "WARNING: Manual BrickLink Studio verification not confirmed; GUI compatibility is not asserted"
    return True, "Manual Studio verification recorded as pass"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", required=True)
    parser.add_argument("--project-root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    passed, reason = check(args.version, args.project_root)
    if reason.startswith("WARNING:"):
        print(f"::warning::{reason}")
    print(f"LEGO RELEASE GATE: {'PASS' if passed else 'BLOCKED'} — {reason}")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())

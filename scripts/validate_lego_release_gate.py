#!/usr/bin/env python3
"""Fail closed for stable LEGO releases lacking manual Studio approval."""
from __future__ import annotations

import argparse
import re
from pathlib import Path

VERSION = re.compile(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)(?:-([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?")


def check(version: str, root: Path) -> tuple[bool, str]:
    match = VERSION.fullmatch(version)
    if not match:
        return False, "Invalid release version; expected a semantic version"
    if match.group(1):
        return True, "Prerelease: manual Studio gate remains pending for stable release"
    results = root / "examples/studio-compatibility/manual-studio-results.md"
    try:
        statuses = re.findall(r"^\s*\*\*Status:\*\*\s*(\S+)\s*$", results.read_text(encoding="utf-8"), re.MULTILINE)
    except OSError:
        return False, "Manual BrickLink Studio verification results missing"
    if statuses != ["pass"]:
        return False, "Stable release requires manual BrickLink Studio verification status pass"
    return True, "Stable release manual Studio gate satisfied (recorded approval)"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", required=True)
    parser.add_argument("--project-root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    passed, reason = check(args.version, args.project_root)
    print(f"LEGO RELEASE GATE: {'PASS' if passed else 'BLOCKED'} — {reason}")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())

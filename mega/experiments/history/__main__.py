"""Command line for the snapshot history experiment."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import build_report


def main() -> int:
    parser = argparse.ArgumentParser(description="Build an offline MEGA snapshot history report")
    parser.add_argument("--root", required=True, help="League repository root")
    parser.add_argument("--out", required=True, help="Directory for index.html and report.json")
    parser.add_argument("--history-dir", help="Explicit directory in which to save this snapshot version")
    args = parser.parse_args()
    try:
        report = build_report(Path(args.root), Path(args.out), args.history_dir)
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(2, f"history: {exc}\n")
    print(json.dumps({
        "snapshotId": report["snapshotId"],
        "rows": len(report["rows"]),
        "versions": len(report["versions"]),
        "savedNewVersion": report["savedNewVersion"],
        "out": str(Path(args.out).resolve()),
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

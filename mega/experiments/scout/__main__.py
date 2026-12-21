"""Generate the local MEGA opponent scouting report."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

from mega.experiments.scout.report import build_report
from mega.experiments.scout.render import write_report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True, help="корень назначенного worktree")
    parser.add_argument("--out", type=Path, required=True, help="каталог автономного HTML и report.json")
    args = parser.parse_args(argv)
    try:
        report = build_report(args.root)
        html_path, json_path = write_report(report, args.out)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"Скаутский отчёт не создан: {exc}", file=sys.stderr)
        return 1
    print(f"HTML: {html_path.resolve()}")
    print(f"JSON: {json_path.resolve()}")
    print(f"Снимок {report['snapshotId']}; сезонIndex={report['seasonIndex']}; weekIndex={report['weekIndex']}; "
          f"выборка={report['coverage']['eligibleGames']} игр")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

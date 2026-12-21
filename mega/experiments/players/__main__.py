"""Command line entry point for the players experiment."""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

from mega.experiments import ASSET_DIR
from .analytics import build_report
from .render import render_html


def main() -> int:
    parser = argparse.ArgumentParser(description="Build the experimental MVP Race and player stats report")
    parser.add_argument("--root", type=Path, default=Path("."), help="repository root")
    parser.add_argument("--out", type=Path, required=True, help="output directory")
    args = parser.parse_args()
    report = build_report(args.root)
    output = args.out if args.out.is_absolute() else args.root / args.out
    output.mkdir(parents=True, exist_ok=True)
    if ASSET_DIR.is_dir():
        shutil.copytree(ASSET_DIR, output / "assets", dirs_exist_ok=True)
    (output / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (output / "index.html").write_text(render_html(report), encoding="utf-8")
    print(f"Снимок {report['snapshotId']}: игроков {report['summary']['playerRows']}, MVP-кандидатов {len(report['races']['mvp'])}")
    print(f"HTML: {output / 'index.html'}")
    print(f"JSON: {output / 'report.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

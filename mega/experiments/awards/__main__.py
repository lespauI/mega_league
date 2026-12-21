"""Build the independent weekly awards report."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

from mega.experiments import ASSET_DIR
from mega.experiments.awards.html import render_html
from mega.experiments.awards.report import build_report, load_inputs


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Build the MEGA weekly awards experiment.")
    parser.add_argument("--root", type=Path, required=True, help="Repository root for validated inputs")
    parser.add_argument("--out", type=Path, required=True, help="Output directory for index.html and report.json")
    parser.add_argument("--week-index", type=int, help="Zero-based week index (default: import metadata)")
    parser.add_argument("--stage-index", type=int, help="Stage index (default: import metadata)")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_arg_parser().parse_args(argv)
    root = args.root.resolve()
    out = args.out if args.out.is_absolute() else root / args.out
    out.mkdir(parents=True, exist_ok=True)
    if ASSET_DIR.is_dir():
        shutil.copytree(ASSET_DIR, out / "assets", dirs_exist_ok=True)
    report = build_report(load_inputs(root), week_index=args.week_index, stage_index=args.stage_index)
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / "index.html").write_text(render_html(report), encoding="utf-8")
    print(f"Created {out / 'index.html'} and {out / 'report.json'}")
    print(f"Snapshot {report['snapshotId']} · seasonIndex={report['seasonIndex']} · weekIndex={report['weekIndex']}")
    print(f"Awards: {len(report['rows'])} · weeks: {len(report['availableWeeks'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

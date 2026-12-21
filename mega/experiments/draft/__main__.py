"""Build the standalone draft experiment report."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil

from mega.experiments import ASSET_DIR
from .analytics import load_report
from .report import render_html


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build the isolated draft re-evaluation report.")
    parser.add_argument("--root", type=Path, required=True, help="repository root containing the validated input snapshot")
    parser.add_argument("--out", type=Path, required=True, help="output directory (relative paths are resolved from --root)")
    args = parser.parse_args(argv)
    root = args.root.resolve()
    out = args.out if args.out.is_absolute() else root / args.out
    out.mkdir(parents=True, exist_ok=True)
    report = load_report(root)
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / "index.html").write_text(render_html(report), encoding="utf-8")
    source_assets = ASSET_DIR / "teams"
    target_assets = out / "assets" / "teams"
    target_assets.mkdir(parents=True, exist_ok=True)
    assets = sorted(source_assets.glob("*.png"))
    if len(assets) != 32 or not (source_assets / "az.png").is_file():
        raise RuntimeError("The local MEGA team-crest set is incomplete")
    for asset in assets:
        shutil.copyfile(asset, target_assets / asset.name)
    print(f"Draft report written to {out}")
    print(f"Copied {len(assets)} local team crests")
    print(f"Snapshot {report['snapshotId']}; linked {report['summary']['linkedPlayers']}/{report['summary']['draftedPicks']}; undrafted {report['summary']['undraftedRookies']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

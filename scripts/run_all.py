#!/usr/bin/env python3
"""Full analysis runner; task definitions live in pipeline_tasks.py."""

import argparse
from pathlib import Path
import subprocess

from pipeline_tasks import pipeline_succeeded, run_pipeline
from run_utils import run_command


def main(season_index: int | None = None, *, staged: bool = True, publish: bool = True, fetch_portraits: bool = False):
    results = run_pipeline("full", season_index, executor=run_command, staged=staged, publish=publish, fetch_portraits=fetch_portraits)
    if not pipeline_succeeded(results):
        for result in results:
            if result.error and result.returncode is None:
                print(f"{result.description}: {result.error}")
        raise SystemExit(1)
    if publish:
        print("Active-season analysis complete.")
        print("Results: output/; browser data: docs/data/; open index.html at the repository root.")
    else:
        print("Active-season staged validation passed.")
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run analysis for one CSV season")
    parser.add_argument("--season-index", type=int,
                        help="Zero-based CSV season index (defaults to the active import)")
    parser.add_argument("--validate-only", action="store_true",
                        help="Run a staged build and validation without publishing generated files")
    parser.add_argument("--fetch-portraits", action="store_true", help="Download missing Weekly portraits from EA and ESPN")
    args = parser.parse_args()
    main(season_index=args.season_index, publish=not args.validate_only, fetch_portraits=args.fetch_portraits)
    if not args.validate_only:
        subprocess.run(["node", str(Path(__file__).with_name("weekly_pitch.cjs")), "--prepare"], check=True)

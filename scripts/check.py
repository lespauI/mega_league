#!/usr/bin/env python3
"""Run fixture checks, optionally a staged build and current-site browser smoke tests."""

import argparse
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
NODE_CHECKS = ("current_elo", "shared_csv", "data_manifest", "weekly_pitch", "scorigami")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", action="store_true", help="Also run a full staged build without publishing")
    parser.add_argument("--site", action="store_true", help="Also validate the existing published site")
    parser.add_argument("--browser", action="store_true", help="Also run current-cycle browser smoke tests (requires npm ci and Playwright)")
    # Compatibility with existing weekly commands. All active failures are fatal.
    parser.add_argument("--allow-known-cap-failures", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    commands = [
        ("Python fixture suite", [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py"]),
        ("Week numbers", [sys.executable, "scripts/tests/test_week_numbers.py"]),
        *[(f"Node {name}", ["node", f"scripts/tests/test_{name}.mjs"]) for name in NODE_CHECKS],
    ]
    if args.build:
        commands.append(("Full staged build", [sys.executable, "scripts/run_all.py", "--validate-only"]))
    if args.site:
        commands.append(("Published site", [sys.executable, "scripts/verify_site.py"]))
        commands.append(("Weekly editorial check", ["node", "scripts/weekly_pitch.cjs", "--check"]))
    if args.browser:
        commands.append(("Browser smoke", ["npm", "run", "test:e2e:smoke"]))
    statuses = []
    environment = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    for label, command in commands:
        print(f"\n{label}", flush=True)
        try:
            result = subprocess.run(command, cwd=ROOT, env=environment, text=True,
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        except OSError as exc:
            print(exc)
            statuses.append((label, "FAIL"))
            continue
        print(result.stdout, end="" if result.stdout.endswith("\n") else "\n")
        status = "PASS" if result.returncode == 0 else "FAIL"
        statuses.append((label, status))
    print("\nCheck results")
    for label, status in statuses:
        print(f"{status}: {label}")
    return int(any(status == "FAIL" for _, status in statuses))


if __name__ == "__main__":
    raise SystemExit(main())

# Getting started with MEGA League analytics

Check the [active import](docs/data/import_metadata.json) for the edition, season, week and ELO source. The [league analytics guide](spec/league_analytics.md) explains how to interpret the reports.

## Setup

Install Python 3 and download or clone this repository. Open a terminal in its root folder. Core analytics use the Python standard library; Node.js is needed for JavaScript checks, and Playwright is needed only for browser tests.

## Import league data

Follow the complete [export and update workflow](README.md#export-and-update-workflow). Request **Basic Info** and **Stats** from the NeonSportz export page, retrieve both emailed ZIP attachments through the Codex Gmail plugin (use the original MIME message when the attachment reader does not support ZIPs), and obtain the matching ELO CSV plus the separately maintained user map. Do not manually assemble a partial set of three CSVs or copy archived exports into the active root.

Validate before activation. The example uses Season 2 and its opening ELO column. Check the incoming export and approved ELO source before choosing these two arguments for a new cycle.

```bash
python3 scripts/validate_import.py \
  --basic-info-zip /path/to/basic-info.zip \
  --stats-zip /path/to/stats.zip \
  --elo-csv /path/to/mega_elo.csv \
  --users-csv /path/to/MEGA_users.csv \
  --season-index 1 --elo-source-week 0
```

Review the reported season/week. Run the same command with `--activate` to install the fully validated snapshot. Use the actual metadata when the cycle changes.

## Build and view

After each import, refresh and validate game statistics through the NeonSportz API, then run the full pipeline. The importer is incremental by default; `--full-refresh` deliberately refetches all completed games for historical corrections.

```bash
python3 scripts/fetch_performance_evidence.py
python3 scripts/run_all.py
python3 scripts/verify_site.py
python3 -m http.server 8000
```

Open [the local landing page](http://localhost:8000/index.html). Serve the repository root, because browser datasets include root CSVs and files under `output/`. The build validates a complete temporary site before publishing locally. On failure, read the first error; do not substitute historical data or create empty outputs.

After a completed full build, the same snapshot supports smaller refreshes:

```bash
python3 scripts/run_all_stats.py
python3 scripts/run_all_playoff_analysis.py
```

Use `--validate-only` on a runner to check a staged build without updating published files. A changed input snapshot requires another full build.

## Check changes

```bash
python3 scripts/check.py --build --site
```

`--allow-known-cap-failures` is deprecated and has no effect. Archived cap-tool checks are not part of the active suite.

For browser smoke checks after building:

```bash
npm ci
npx playwright install chromium
npm run test:e2e:smoke
```

See the [main README](README.md) for the publication/Git workflow and the [script guide](scripts/README.md) for individual commands. The Roster Cap Tool and Depth Chart are retired. Their source snapshot is preserved in `archive/madden-27/roster-tools-2026-12-19/`; roster rankings and charts remain active.

# MEGA League analytics — Madden 27

The current **Madden 27 Season 2** build uses the December 20, 2026 NeonSportz export during **Regular Season Week 5** (`seasonIndex=1`, franchise year 2027). The snapshot contains 66 completed regular-season games, including two in Week 5, across the full 272-game schedule. The [Season 1 archive](archive/madden-27/season-1-regular-season/index.html) contains the final November 11 regular-season exports and standings.

The full build publishes team and player performance, standings and playoff projections, ELO and rankings-based strength of schedule, and roster rankings. The Roster Cap Tool and Depth Chart were retired from the active site on December 19, 2026; their source snapshot is preserved at [archive/madden-27/roster-tools-2026-12-19/](archive/madden-27/roster-tools-2026-12-19/). Roster rankings and charts remain active.

The [season-opening ELO image](docs/data/elo_season2_week0.jpg) supplies ratings and GM labels for all 32 teams. The active column in [`mega_elo.csv`](mega_elo.csv) is `Week 0+`. The Week 8 and 15 columns hold Season 1 ratings. [`MEGA_users.csv`](MEGA_users.csv) maps GM labels to the usernames from the new NeonSportz team export.

In [import metadata](docs/data/import_metadata.json), `exportStageIndex` and `exportWeekIndex` describe the export's stage and zero-based week. `completedThroughWeek` is the latest regular-season week with a completed result, and `nextScheduledWeek` is the earliest week with an unplayed, non-superseded regular-season game. The two can be equal while a week is in progress. When the schedule is complete, `nextScheduledWeek` uses the latest completed week plus one.

Madden 26 exports and results remain isolated in [the archive](archive/madden-26/README.md). Calculation formulas, cap math and OVR models are preserved; OVR calibration has not been revalidated for the new game.

[Как читать статистику MEGA](spec/league_analytics.md) · [План улучшений и критерии проверки](REFACTOR_PLAN.md)

## MEGA Weekly

Run `python3 scripts/run_all.py` from the repository root after validating the import and performance evidence. [MEGA Weekly](index.html) opens the last regular-season week with a nonempty schedule and all games completed. The archive follows the same rule, including bye weeks. Live dashboards, standings and playoff odds use the current snapshot even during a partial week. Before the first result the schedule and roster links remain on the landing page. During the first partial week the newspaper links to the live statistics while waiting for a complete issue.

The staged build reads the shared inputs, verifies the core artifacts, builds all 14 analytics modules and renders the publication under `docs/weekly/`. The [report catalog](catalog.html) keeps the original navigation. Keep both build manifests, the generated publication including `docs/weekly/snapshots/`, and the maintained scripts, fonts and styles in `analytics_ui/` together. The public pages do not require a local preview cache. To download missing portraits during a refresh, use `python3 scripts/run_all.py --fetch-portraits`. By default the build reuses published images and team marks.

Use the [MEGA sync and editorial prompt](analytics_ui/ARTICLE.md) for a Codex refresh. The full build runs `node scripts/weekly_pitch.cjs --prepare` and writes a snapshot-specific editorial task under `.cache/weekly-editor/` when needed. The agent writes a new issue only when a fully played week has no authored column. Use `node scripts/weekly_pitch.cjs --preview <trial.json>` for an unpublished trial with the shared article renderer. Run `node scripts/weekly_pitch.cjs --facts` to inspect leads without rewriting an existing issue.

For browser checks after installing Playwright, run `node scripts/tests/review_portal.cjs --site`. For isolated design work, `python3 scripts/review_analytics.py --all` still builds a local preview at `analytics_ui/home.html`.

## Architecture

This is a Python analytics pipeline with a static HTML/JavaScript frontend. There is no backend service or database.

```text
Root NeonSportz CSV exports
  ├─ scripts/ + stats_scripts/ → output/ CSV/JSON → docs/ dashboards
  ├─ scripts/ report generators → docs/ HTML with embedded results
  └─ docs/ → active dashboards and reports

scripts/review_analytics.py → docs/weekly/
scripts/generate_index.py → index.html and catalog.html
archive/madden-26/ → historical snapshot, isolated from current inputs
```

Reusable implementations live in the `mega/` Python package. `scripts/` and `stats_scripts/` retain compatible commands and import paths. The package separates input contracts, standings, stats, roster/draft calculations, reporting, and pipeline infrastructure.

`mega/pipeline/execution.py` defines the shared task graph, and `mega/pipeline/artifacts.py` registers generated files and browser datasets. Pipeline commands build in a clean staging workspace and publish only after output and site validation. `output/build_manifest.json` identifies the input snapshot and hashes generated artifacts; its browser copy is `docs/data/build_manifest.json`. `docs/site_manifest.json` declares pages and their artifact/data requirements. `docs/data/data_manifest.json` resolves browser dataset keys to concrete URLs for the active cycle.

| Area | Main code | Purpose |
| --- | --- | --- |
| Playoff and draft race | `scripts/run_all_playoff_analysis.py`, `mega/standings/` | Monte Carlo probabilities, shared completed-game standings, schedule strength, team scenarios, draft order |
| Stats and trades | `scripts/run_all_stats.py`, `mega/stats/` | Team statistics, player usage, rankings, trade-aware team stints |
| ELO SoS | `scripts/calc_sos_elo.py` and season wrappers | Opponent ELO, schedules, strength-of-schedule tables |
| Roster and draft reports | `mega/roster/`, `mega/draft/`, `mega/reporting/` | Roster scores, draft classes, player exports |
| Roster rankings | `scripts/power_rankings_roster.py` | Roster scores, team exports and charts |
| Archived roster tools | `archive/madden-27/roster-tools-2026-12-19/source.zip` | Retired Roster Cap Tool and Depth Chart source snapshot; see its README before inspection or restoration |
| OVR research | `scripts/players_ovr/` | Position formulas, model training, position-change analysis |

`docs/` contains both reusable application code and generated reports. The rendered Madden 26 reports moved to the archive; active applications remain in place, while the retired roster editors are archived separately. Current playoff calculations read the ELO week from cycle metadata, and browser charts use the generated one-week `docs/data/current_elo.csv` view while retaining the raw multiweek ELO file. Formula references remain in `Formula.md` and `spec/`. Saved coefficients, the guard model, and the attribute reference remain under `output/` as explicit exceptions to clearing generated data.

See [AGENTS.md](AGENTS.md) for module responsibilities, data contracts, rollover constraints, and testing instructions. The [dashboard catalog](docs/README.md) and [script guide](scripts/README.md) describe the retained implementations. The [previous README](archive/madden-26/reference/README.md) retains the detailed Madden 26 workflows.

## Export and update workflow

1. Go to the [MEGA export page](https://neonsportz.com/leagues/MEGA/export).
2. Set the delivery email to **lespaul1488@gmail.com**.
3. Export both **Basic Info** and **Stats**.
4. Use the connected **Codex Gmail plugin** to find the **two export emails** addressed to that mailbox. Forwarded delivery to the connected account is valid. For ZIPs marked unsupported by the attachment reader, request the original message in Gmail’s raw format, decode its base64url MIME payload, and extract the exact ZIP MIME part locally; this plugin route works without Gmail browser automation. Check ZIP integrity and remove temporary MIME files. If neither plugin route is available, explain the specific limitation and ask before using a browser. See [service access policy](AGENTS.md#prefer-codex-plugins-over-browser-automation).
5. Validate both ZIPs and the matching ELO CSV before changing active files:

   ```bash
   python3 scripts/validate_import.py \
     --basic-info-zip /path/to/basic-info.zip \
     --stats-zip /path/to/stats.zip \
     --elo-csv /path/to/mega_elo.csv \
     --users-csv /path/to/MEGA_users.csv \
     --season-index 1 --elo-source-week 0
   ```

   Validation does not change active files. `MEGA_users.csv` is maintained separately from the NeonSportz ZIPs; it preserves approved GM labels and raw exported usernames and is checked against `MEGA_teams.csv.userName`. A blank username is valid when the team export contains a blank username. After reviewing the reported season/week, run the same command with `--activate`. It installs the canonical CSVs and matching metadata together. Leave `archive/madden-26/` unchanged.
6. Run `python3 scripts/fetch_performance_evidence.py` to refresh completed-game statistics and required player histories directly from the public NeonSportz API. The same command refreshes the public Transactions log in `data/transactions.json` (newest first, stopping at the previous head). Use `--full-refresh` after historical corrections. Incremental reuse is the default. Before any regular-season result, the command confirms the empty completed-game inventory with the API. Use `--full-refresh` for a complete refetch or historical box-score corrections. The command validates the entire snapshot before replacing the compact `data/performance_evidence/manifest.json` and `snapshot.tar.gz` inputs (expanded JSON stays in ignored `.cache/`); it needs no browser or login. See the [performance input contract](spec/force_win_exclusion.md). This validates participation, totals and trade attribution before excluding Force Wins; raw official results remain intact. Run `python3 scripts/run_all.py` from the repository root. The runner stages calculations, validates SoS and required outputs, then publishes the complete generated set. Inspect the refreshed dashboards.

   **Editorial step before publication.** Continue at section 2 of the [MEGA sync and editorial prompt](analytics_ui/ARTICLE.md). Follow [the editor prompt](analytics_ui/EDITOR.md) for a new task, run `node scripts/weekly_pitch.cjs --preview`, review the generated page on mobile and desktop against the trial, then run `node scripts/weekly_pitch.cjs --install`, then run `python3 scripts/check.py --site` and, once an issue exists, `node scripts/tests/review_portal.cjs --site`. For a new issue, run `node scripts/weekly_announcement.cjs --prepare` and include the reviewed JPEG under `analytics_ui/covers/` alongside `analytics_ui/article.js`. An in-progress week updates live data only.
7. Commit the updated inputs and intended generated results on a feature branch, then push the branch to Git. Review the staged files before committing. The full build manifests, browser data manifest, existing published results, and generated pages belong to the publication. The registered publication output families are explicitly versionable; the artifact registry defines which generated files belong in the site. See the publication policy below.
8. Open a pull request, review the changes and checks, then **merge the pull request into `master`**. GitHub Pages publishes this repository from `master`, path `/`; pushing a feature branch alone does not update the live site. Verify the Pages configuration if hosting changes.
9. Wait for the GitHub Pages build **and deployment** for the merged commit to succeed. A successful build with a queued or waiting deployment is not a live update. Inspect failures and report any external blocker instead of claiming completion.
10. Open the public landing page and the active season’s SoS page after deployment. Verify the last completed issue and its headline separately from the live stage, week, update date and representative schedules or standings. When regular-season results exist, also verify the [public playoff table](https://lespaui.github.io/mega_league/docs/playoff_race_table.html). Verify the live metadata snapshot ID matches the local import. If caching is suspected, use a commit-specific query parameter and check again. Report the live link and verification result; if deployment is still pending, say so explicitly.

For a newly authored issue, finish the league publication with the [NeonSportz announcement](analytics_ui/ARTICLE.md#6-анонс-в-neonsportz-после-публикации) after step 10. Run `node scripts/weekly_announcement.cjs` to verify the deployed issue and cover and generate the copy. The sync agent uses Yab to post once per season and issue. Skip announcements for stats-only and website-only updates.

For an ordinary request to refresh NeonSportz data and push/publish the update, complete steps 1–10, including the PR merge and live verification. Stop at a feature branch only when the user explicitly requests branch-only or PR-only delivery. Documentation alone does not authorize running the workflow.

## Start a new season

1. Follow the [export workflow above](#export-and-update-workflow) to validate and activate fresh NeonSportz data. Core inputs are `MEGA_teams.csv`, `MEGA_games.csv`, `MEGA_players.csv`, and `MEGA_rankings.csv`. The importer checks draft/trade exports, users, and the selected ELO column. Once any regular-season game is complete, all six positional-stat exports and current regular-season rankings are required. See [input columns](spec/data_inputs.md). Do not copy archived league rows into current inputs.
2. Inspect the new schema and actual season/week indices. Madden **27** is the game edition; it does not determine the franchise draft year or CSV `seasonIndex`.
3. Review the validated cycle metadata before running calculations. Runners accept the zero-based CSV `--season-index`; ELO artifact names use a one-based display season internally. `--start-row` is deprecated and ignored. Keep the ELO source week distinct from the export week.
4. Run the appropriate pipeline. The first run after import should be `python3 scripts/run_all.py`; it stages stats, ELO and rankings SoS, playoff reports, roster rankings, browser data, and navigation together. Stats-only and playoff-only runs require a completed full-build manifest for the same input snapshot.
5. `python3 scripts/generate_index.py` renders the landing page and catalog using the existing publication. It reads `docs/site_manifest.json` and links an artifact-backed page only when its files match `output/build_manifest.json` for the active snapshot. With missing core exports it shows an awaiting-data message.
6. Serve the repository root with `python3 -m http.server 8000` and open [the local site](http://localhost:8000/index.html). Root CSV and output paths are part of the frontend contract.

Pipeline commands after the import and season review:

```bash
python3 scripts/run_all_stats.py
python3 scripts/run_all_playoff_analysis.py
python3 scripts/run_all.py
```

The shared task graph runs each prerequisite once, stops after a failure, and validates complete schedules and ELO coverage before browser publication. Playoff Monte Carlo tasks use seed 0, recorded in the build manifest, so full and subset runs reproduce the same simulation inputs. Full builds write a snapshot/schema manifest and publish from staging with rollback. See [the script guide](scripts/README.md) for task selectors.

The retired roster editors and their implementation details are preserved in the [roster-tools archive](archive/madden-27/roster-tools-2026-12-19/README.md). Their former browser storage is outside Git and was not included in the archive. The playoff dashboard community-prediction integration remains disabled until configured with a separate Madden 27 store.

## Verification

Run the fixture suite and Node checks from any working directory by passing the absolute script path, or from the repository root:

```bash
python3 scripts/check.py
```

Run the fixture suite, Node checks, full staged build, and assembled-site validation together:

```bash
python3 scripts/check.py --build --site
```

The `--allow-known-cap-failures` option is deprecated and has no effect. Archived cap-tool checks are not part of the active suite.

After a full build has published locally, validate the assembled tree and run the current-cycle browser smoke suite:

```bash
python3 scripts/verify_site.py
npm ci
npx playwright install chromium
npm run test:e2e:smoke
```

An installed Chrome can be used explicitly with `PLAYWRIGHT_CHROMIUM_CHANNEL=chrome npm run test:e2e:smoke`.

`python3 scripts/check.py --build --site --browser` combines fixture, Node, current-site and browser checks. The active E2E configuration uses a single Chromium project. Roster Cap Tool and Depth Chart checks are preserved only in the roster-tools archive.

## Publication policy

The repository root remains the hosting surface: `index.html`, maintained `docs/` applications, generated reports, root CSV inputs, and browser-consumed `output/` files. Do not serve only `docs/`. Publishing a site externally or changing hosting configuration is a separate operation.

Registered generated text files are normalized to LF before hashing, matching `.gitattributes`; committing and checking out the publication therefore preserves manifest hashes. Raw inputs and protected assets are not changed by this assembly step.

Each full build emits `output/build_manifest.json`, `docs/data/build_manifest.json`, and `docs/data/data_manifest.json`. Keep both build manifests and the data manifest with the generated files they describe when committing a refresh. Existing tracked publication files remain tracked. The registered publication output families are allowed by `.gitignore`; optional research output and temporary files remain ignored. When adding a new artifact family, update its registry entry and the publication allowlist together. Stage only intended files listed in the build manifest’s `artifacts` map. Protected formulas/models are versioned separately and never treated as disposable build output.

Subset builds require a complete same-snapshot full build. All manifest-listed files must still match their hashes. Navigation rendering runs no calculations. A failed build leaves the previous publication intact; successful builds clean obsolete generated files recorded by an earlier manifest. A season-opening build preserves season-specific schedules and ELO SoS exports.

Core Python calculations use the standard library; optional OVR/plotting workflows have additional dependencies. Frontend applications use vanilla JavaScript and browser storage.

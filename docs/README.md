> **Madden 27 current cycle:** Season 2 (`seasonIndex=1`) with season-opening ELO. The runners default to the [active import](data/import_metadata.json).

# Docs & Dashboards Overview

The `docs/` folder is the static site for the MEGA League project. The maintained page inventory is `docs/site_manifest.json`; the root navigation checks it against `output/build_manifest.json` before linking artifact-backed pages. HTML pages can be served from the repository root with `python3 -m http.server 8000`. Maintained dashboards use `shared/data.js` and logical keys from `data/data_manifest.json`; URLs resolve relative to that manifest, including when hosted under a project subpath. Missing manifests or datasets produce explicit errors.

## MEGA Weekly

[The home page](../index.html) shows the latest fully played week. [The catalog](../catalog.html) retains the original dashboard links. Run `python3 scripts/run_all.py` to refresh both. Edit the templates in `analytics_ui/` and the adapters in `mega/experiments/`. The pipeline generates `weekly/` and preserves the observed history in `weekly/snapshots/`.

The latest issue distinguishes the completed week from the current standings. Choosing a club stores it on the device for this Madden edition. The team profile links to [match results](weekly/index.html#results), the next opponent and playoff odds. **Лига → [Power Rankings](weekly/report.html?detail=power)** opens the league report. [Playoff Race](weekly/report.html?view=playoff_race.html) puts the selected conference and division first and preserves standings within each division.

The site search and chart library share the search index in `analytics_ui/shared.js`. Chart links use the metric IDs in `pair` to open a specific comparison.

[Моя команда](weekly/index.html) and the roster report use `MEGA.rosterRanks` from the verified `output/power_rankings_roster.csv`, preserving the published ranks even when rounded scores tie. [Аналитика](weekly/stats.html) opens the topic directory. The deep links `#quadrants`, `#pairs` and `#topics` open the quadrants, correlations and full catalog.

[Roster trends](weekly/roster.html) compare all 32 clubs. Open **Моя команда → Динамика состава**. The default relative scale matches Roster Power Rankings. The absolute scale (`?scale=absolute`) fixes each unit's mean and standard deviation at Season 1 Week 12, the earliest available export. Both modes rank clubs within each observation. Hover, focus or tap a point for the five weighted contributions and the largest position changes. A colored marker indicates a move of at least two points since the previous observation. Dashed lines span missing periods.

Roster model v3 combines passing offense (25%), rushing offense (20%), coverage (20%), pass rush (20%) and run defense (15%). It selects one starter per offensive line position, three WRs (45/35/20) and two HBs (75/25) by OVR. FB carries no weight. Role-specific attributes and linear Superstar and X-Factor bonuses are documented in the [ranking report](power_rankings_roster.html). Each history player entry stores name, OVR, development tier, role score and share of the position group. The history file uses `modelVersion` to prevent mixing formulas. The Weekly snapshots record `rosterModelVersion` for their derived `rosterStrength` fields.

The full runner passes `--history` to the roster task. It carries forward `data/roster_history.js` and replaces the current week's entry on each import. Week 0 represents the preseason. Preserve the file alongside the build manifests. To audit the initial ten observations, run `python3 scripts/backfill_roster_history.py /tmp/mega-roster-baseline.js` from the repository root with Git history available. The backfill uses the latest available exports from Season 1 Week 12 through Season 2 Week 5, including the verified November 11 regular-season ZIP. It never writes to the archive. Later builds need no Git access.

## Playoff & SoS

| Page                          | Purpose                                                     | How to (re)generate                                                               |
|-------------------------------|-------------------------------------------------------------|-----------------------------------------------------------------------------------|
| `playoff_race.html`          | Generated playoff race report for the active snapshot       | `python3 scripts/run_all.py` or the playoff selector after a full build |
| `playoff_race_table.html`    | Generated AFC/NFC playoff probabilities and remaining SoS   | Shared pipeline task; checks the active artifact manifest      |
| `sos_season2.html` | Active Season 2 ELO table, opponents, bars and scatter plot | Uses the season and ELO column declared by the import |
| `sos_graphs.html`            | Rankings-based SoS visualizations                            | Uses the active rankings SoS output                            |
| `sos_season1.html`, `sos_season3.html`, `sos_season4.html` | Preserved season-specific pages | Retained for compatibility; a mismatched active season shows a clear error. Shared ELO data loading preserves the extra roster-power views in seasons 3/4; rankings SoS remains a separate model |
| `week18_simulator.html` | Available once all earlier games are final. Locks completed games and shows final seeds after Week 18. | Full/playoff pipeline |
| `team_scenarios.html` | Simulated final records and playoff odds by team | Full/playoff pipeline via `output/team_scenarios.json` |
| `playoff_dashboard.html`     | Legacy bracket and community-prediction page             | Not enabled for Madden 27; configure a separate prediction store before generating current data |


## Stats Dashboards

See the [league analytics guide](../spec/league_analytics.md) for metric definitions, sources and limitations. The seven chart pages share `shared/metrics.js`, `shared/charts.js` and `shared/charts.css`. Matchup separates calculations in `shared/matchup.js` from rendering in `shared/matchup_view.js`.

These pages are powered by CSVs under `output/` produced by the stats aggregation pipeline.

| Page                          | Purpose                                                      | Data / generator scripts                                                                                 |
|-------------------------------|--------------------------------------------------------------|----------------------------------------------------------------------------------------------------------|
| `team_stats_explorer.html`   | Interactive explorer for team metrics vs win%                | Uses `output/team_aggregated_stats.csv` and friends; refresh via `python3 scripts/run_all_stats.py`     |
| `team_elo_correlations.html` | Team production against the selected ELO reference | Reads `team_stats` and the one-week `elo` dataset |
| `team_stats_correlations.html` | Pre‑selected cross‑metric correlation views                | Same CSVs as above; refresh via `python3 scripts/run_all_stats.py`                                      |
| `team_player_usage.html`     | Team‑level passing/rushing usage distributions               | Uses `output/team_player_usage.csv`; generated by `stats_scripts/aggregate_player_usage.py` (via `run_all_stats.py`) |
| `rankings_explorer.html`     | Rankings‑focused visualizations                              | Uses `output/team_rankings_stats.csv`; generated by `stats_scripts/aggregate_rankings_stats.py` (via `run_all_stats.py`) |
| `stats_dashboard.html`       | Hub page linking to key stats dashboards and trade tools     | Static HTML that links to the pages above and to `trade_dashboard.html`                                  |

After a full build has created a matching snapshot manifest, refresh stats using:

```bash
python3 scripts/run_all_stats.py
```

## Roster rankings

| Page                                   | Purpose                                                | How to (re)generate / update data                                                 |
|----------------------------------------|--------------------------------------------------------|-----------------------------------------------------------------------------------|
| `power_rankings_roster.html`          | Generated roster power rankings report (table + narrative) | `python3 scripts/run_all.py` (writes CSV + HTML in staging) |
| `power_rankings_roster_charts.html`   | X/Y scatter charts from roster power scores            | Reads `output/power_rankings_roster.csv` produced by `scripts/power_rankings_roster.py` |

The Roster Cap Tool and Depth Chart were retired on December 19, 2026. Their source is preserved in `archive/madden-27/roster-tools-2026-12-19/source.zip`; see that archive README for provenance and isolated inspection guidance. Roster Power Rankings and its charts remain active.

## Misc & Utilities

| Page                          | Purpose                                                   | How to (re)generate / notes                                                       |
|-------------------------------|-----------------------------------------------------------|-----------------------------------------------------------------------------------|
| `draft_class_2027.html` | Madden 27 Season 1 draft, class of 2027 | Separate snapshot from `scripts/generate_draft_class_analytics.py`. The weekly runner preserves it. |
| `matchup_gameplan.html`      | Matchup/gameplan helper page                              | Reads rankings, team stats, usage and performance games through the browser manifest      |
| `trade_dashboard.html`       | Trades & multi‑team player dashboard                      | Reads `output/player_moves.json` via `player_moves`. Includes trades, FA signings and regular-season stats by club. |
| `tools_guide.html`           | Human‑authored guide linking to key tools and dashboards  | Static; kept in sync with `index.html` and this README manually                  |

If you add a new dashboard under `docs/`, consider:
- Which CSV/JSON outputs it reads from.
- Which orchestrator or stats script should be mentioned as the primary way to refresh its data.
- Adding a short entry to the appropriate domain table above.

## Source and generated files

Maintained HTML/JS stays under `docs/` for existing URLs. Generated pages are explicitly registered in `mega/pipeline/artifacts.py`; their Python renderers live under `mega/reporting/` where extracted. Never delete all HTML or all `output/` files as cleanup. `docs/shared/elo_sos.js` and `sos_elo_season.js` share season-aware ELO data preparation without combining it with rankings-based SoS.

Run `python3 scripts/verify_site.py` after a local full build. It validates enabled pages, declared datasets, local script/module dependencies, and artifact hashes for the active snapshot. The staged pipeline runs the same gate before publication.

## Performance and official results

Performance charts, recent form, rankings and analytical SoS exclude both teams in Force Win games. The shared policy note explains the exclusion and the unadjusted external ELO reference. Official standings, playoff tiebreakers, the Week 18 simulator and draft ordering retain official results. See [the data contract](../spec/force_win_exclusion.md).

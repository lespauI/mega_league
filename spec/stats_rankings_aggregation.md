# Rankings + Team Stats Aggregation

Script
- `stats_scripts/aggregate_rankings_stats.py`

Purpose
- Combine latest team rankings from `MEGA_rankings.csv` with team metadata/stats to produce a single CSV for correlations.

Inputs
- Performance versions of `MEGA_rankings.csv` and `MEGA_teams.csv`, plus `output/team_aggregated_stats.csv` and the declared `mega_elo.csv` column.
- See the [analytics guide](league_analytics.md) for the distinction between team totals and player sums. The seven required team totals accept integer-valued decimals. Missing, fractional and nonfinite values stop the performance build. Per-game rates are blank when no games qualify.

Outputs
- `output/team_rankings_stats.csv` with columns including:
  - team, conference, division, logoId, teamOvr
  - record: totalWins, totalLosses, totalTies, winPct; home/away splits & win pct
  - raw offense/defense yardage and points; turnovers; cap; schemes
  - latest ranks: rank, off*/def* ranks, ptsForRank, ptsAgainstRank
  - volatility/trend: rankVolatility, earlySeasonRank, lateSeasonRank, rankImprovement
  - derived: offDefRankDiff, combinedRank, offPassRushDiff, defPassRushDiff,
    offYdsPerPt, defYdsPerPt, passRushRatio, defPassRushRatio, offYdsPct, defYdsPct,
    winsPerMillion, ovrPerMillion, ptsRankEfficiency, defRankEfficiency

Behavior
- Picks the latest ranking per team by (seasonIndex, stageIndex, weekIndex); computes intra-season rank volatility and trends.
- Joins team metadata and calculates derived ratios and efficiencies.

Run
- Use `python3 scripts/run_all.py` for a new snapshot or `python3 scripts/run_all_stats.py` after a matching full build.

Acceptance Criteria
- CSV exists and includes all teams present in `MEGA_teams.csv`.
- Latest week selection matches highest weekIndex per team.
- Compare all six yardage columns and `tODiff` with `output/performance/teams.csv` by team. Check per-game derivatives against eligible game counts. Numeric type alone cannot detect silent zero substitution.


# Team Statistics Aggregation

Script
- `stats_scripts/aggregate_team_stats.py`

Purpose
- Aggregate player-level CSVs into team-level metrics (counts, rates, efficiencies) to power visualizations.

Inputs
- `MEGA_passing.csv`, `MEGA_rushing.csv`, `MEGA_receiving.csv`, `MEGA_defense.csv`, `MEGA_punting.csv`, `MEGA_kicking.csv`, `MEGA_teams.csv`
- `output/player_team_stints.csv` (trade-aware per-team/per-player stints; raw and adjusted layers)
- [Performance routing](../mega/inputs/performance.py) resolves the MEGA inputs to the eligible, reconciled versions for the active build.

Outputs
- `output/team_aggregated_stats.csv` with columns including (non-exhaustive):
  - pass_att, pass_comp, pass_yds, pass_tds, pass_ints, pass_sacks, qb_rating
  - turnover debug fields: pass_ints_raw (unadjusted INT sum), pass_ints_adjustment (delta applied)
  - rush_att, rush_yds, rush_tds, rush_fum, rush_broken_tackles, rush_yac, rush_20plus
  - rec_catches, rec_yds, rec_tds, rec_drops, rec_yac
  - def_sacks, def_ints, def_forced_fum, def_fum_rec
  - punts, punts_in_20, fg_att/made, fg_50plus_att/made, xp_att/made
  - totals and derived: total_off_plays/yds/tds, total_turnovers/takeaways
  - rates: pass_yds_per_att, rush_yds_per_att, pass_comp_pct, pass_td_pct, pass_int_pct, sack_rate
  - more derived: rush_td_pct, rush_broken_tackle_rate, rec_yac_pct, td_per_play, yds_per_play, turnover_diff,
    per-game splits and ratios, pass_rush_ratio

Behavior
- [Team aggregation](../mega/stats/team.py) joins eligible stats by canonical team display name. [Stints](../mega/stats/stints.py) separate each player's contributions by season, team and roster ID.
- The [performance stage](force_win_exclusion.md) reconciles duplicate player records and excludes Force Wins before building stints. Legacy proportional scaling is bypassed in this pipeline. A stint's `*_raw` fields describe its inputs at this stage, after eligibility filtering.
- Passing, rushing and receiving volumes sum the respective stint fields. Defensive and special teams metrics use the eligible position files. Team games and record come from the performance team file.
- `total_off_yds` sums player passing and rushing yards. `turnover_diff` subtracts interceptions thrown and rushing fumbles from defensive interceptions and fumble recoveries. These measures have separate sources from team box-score `offTotalYds` and `tODiff`.
- `fg_pct` and `fg_50plus_pct` stay blank without attempts. A missed attempt with no makes yields 0%.
- `explosive_plays` counts only rushes of 20+ yards. See the [analytics guide](league_analytics.md) for denominator and display caveats.

Run
- Use `python3 scripts/run_all.py` for a new snapshot or `python3 scripts/run_all_stats.py` after a matching full build.

Acceptance criteria
- One row per team. Verify W/L/T and game counts against eligible games, and offensive volumes against stints for the same team.
- Verify `pass_ints_raw` against the sum of `passTotalInts_raw`, `pass_ints` against the sum of `passTotalInts` and `pass_ints_adjustment` against their signed difference (adjusted minus raw).
- Preserve independently reconciled team and player totals and the source reconciliation notes.

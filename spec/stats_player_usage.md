# Player Usage Aggregation

Script
- `stats_scripts/aggregate_player_usage.py`

Purpose
- Calculate team-level distribution metrics for catches and rushing attempts; attach selected efficiency stats.

Inputs
- `output/player_team_stints.csv` (per-team/per-player offensive stints; adjusted for trades)
- `MEGA_teams.csv`
- `output/team_aggregated_stats.csv` (for efficiency fields like qb_rating, sack_rate, etc.)

Outputs
- `output/team_player_usage.csv` with columns including:
  - `team_games`, `total_catches` and `rushing_attempts` provide eligible sample sizes.
  - `*_target_share` fields measure shares of catches by position. The `wr1` through `wr3` fields identify leading receivers across positions with at least five catches. The rushing leaders need at least ten attempts. Shares use the full team total.
  - pass_concentration (HHI*10000), rush_concentration (HHI*10000)
  - TE1 name/catches, RB1/RB2 shares, RBBC flag
  - derived styles: pass_distribution_style, rush_distribution_style
  - selected efficiency joins: qb_rating, pass_int_pct, sack_rate, pass_td_pct, pass_comp_pct,
    rush_broken_tackle_rate, rush_yds_per_att, pass_yds_per_att, yds_per_play, td_per_play,
    turnover_diff, explosive_plays_per_game, def_sacks_per_game, rush_td_pct, drop_rate,
    rec_yac_pct, total_turnovers, pass_rush_ratio

Behavior
- Aggregates per-team catch/rush totals by position using the **stint** table:
  - Reads `output/player_team_stints.csv` and groups rows by `team` (canonical display name).
  - Uses the **adjusted** stint fields (`recTotalCatches`, `rushTotalAtt`, etc.) so that traded players’ contributions
    match the trade-aware splits used in `team_aggregated_stats.csv`.
- Computes shares and concentration indices from stint rows that belong to each canonical team; a traded player only
  contributes usage to the teams that appear in their stints, and the [performance stage](force_win_exclusion.md) has already reconciled duplicate records.
- Determines usage style heuristics (Concentrated/Balanced/Spread; Bellcow/RBBC/Feature Back).
- Is consistent with the trade-aware contracts enforced by:
  - `output/player_team_stints.csv` (per-team/per-player season stints).
  - `scripts/verify_trade_stats.py` (invariant checks and traded-players report).

Run
- Use `python3 scripts/run_all.py` for a new snapshot or `python3 scripts/run_all_stats.py` after a matching full build.

Acceptance Criteria
- CSV exists with one row per team.
- Shares sum logically (e.g., WR/TE/RB catch shares ≈ 100% when data present).
- Joins to aggregated team stats populate efficiency fields when available.

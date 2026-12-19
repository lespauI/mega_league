# Strength of Schedule — Rankings-Based

Script
- `scripts/calc_sos_by_rankings.py`

Purpose
- Compute remaining and past strength of schedule (SoS) using normalized team performance rankings.

Inputs
- The pipeline uses weekly performance rankings for analytical SoS. Original `MEGA_rankings.csv` ranks feed the separate official draft file.
- `MEGA_games.csv` — to split remaining vs past opponents (`status` 1 vs 2/3/4)
- `MEGA_teams.csv` supplies conference membership. Official W/L/T come from game scores.

Outputs
- `output/official_ranked_sos_by_conference.csv` retains Force Wins for draft analysis.
- `output/ranked_sos_by_conference.csv` excludes Force Wins from opponent strength and schedule averages, retaining official records. Its columns include
  - team, conference, W, L, T, remaining_games
  - ranked_sos_avg, ranked_sos_sum
  - past_ranked_sos_avg, total_ranked_sos

Behavior
- Normalizes ranks to 0..1 where higher is stronger (offense/defense/overall blended).
- Builds opponent lists for remaining and past games; averages opponents’ strength.
- Sorts by conference and desc remaining average in output.

Run
- Use `python3 scripts/run_all.py` for a new snapshot or `python3 scripts/run_all_playoff_analysis.py` after a matching full build.

Acceptance Criteria
- Output exists at `output/ranked_sos_by_conference.csv`.
- Each team has `remaining_games` equal to count of eligible `status == 1` matchups in the selected season.
- Columns present and numeric fields parse as floats/ints.
- Conferences align with `MEGA_teams.csv`.


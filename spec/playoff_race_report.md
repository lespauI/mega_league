# Playoff Race Report (HTML)

Script
- `scripts/playoff_race_html.py`

Purpose
- Produce a comprehensive HTML report embedding the interactive table and a summary of standings and key races.

Inputs
- `output/playoff_probabilities.json`
- `output/ranked_sos_by_conference.csv`
- `MEGA_teams.csv`, `MEGA_games.csv` (for remaining opponents/ranks)

Outputs
- `docs/playoff_race.html`

Behavior
- Builds per-conference playoff picture (leaders + WC + bubble) with SoS tags and remaining games.
- Embeds `playoff_race_table.html` via iframe; includes legend and analysis sections.
- Displays a snapshot of leaders and wild-card contenders using report-specific sorting. See `get_playoff_picture` for the ordering.

Run
- Use `python3 scripts/run_all.py` for a new snapshot or `python3 scripts/run_all_playoff_analysis.py` after a matching full build.

Acceptance Criteria
- HTML and the embedded table are present and use the same snapshot.
- Division leaders match sort by win% and tiebreak-ready ordering.
- Sections render on mobile (table iframe height adjusts via postMessage).


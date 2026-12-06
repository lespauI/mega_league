# Madden 27 Season 1 regular-season archive

The November 11, 2026 NeonSportz export captures the 2026 regular season at the Wild Card advance. The 32 teams played 17 games apiece. All 272 final scores reconcile to the exported team records and point differentials. The Chiefs (16–1) and Cowboys (14–3) earned the AFC and NFC first-round byes.

- [Final standings, Week 18 scores, and Wild Card matchups](index.html)
- [Official standings CSV](standings.csv) and [all 272 regular-season results CSV](games.csv). The standings retain all 29 Force Wins.
- [ELO strength of schedule CSV](elo-sos.csv) uses the last supplied Week 15 ratings and covers 243 games after Force Win exclusion.
- [Original Basic Info ZIP](MEGA_neonsportz_basic.zip) and [original regular-season Stats ZIP](MEGA_neonsportz_stats.zip). Basic Info also captures the six scheduled Wild Card games. The Stats ZIP contains NeonSportz's season totals.
- [Archive manifest](manifest.json) and [import metadata](import_metadata.json) identify snapshot `93295d41fe4d0a25` and record the source and file checksums. The independently maintained [ELO table](mega_elo.csv) and [GM map](MEGA_users.csv) are included for reproducibility.

The local dashboard build uses this snapshot and reconciles performance evidence against all 272 completed games. Performance statistics and analytical strength of schedule use the 243 games remaining after the 29 Force Wins are excluded.

## Validate the source exports

Run from the repository root:

```bash
snapshot=archive/madden-27/season-1-regular-season
python3 scripts/validate_import.py \
  --basic-info-zip "$snapshot/MEGA_neonsportz_basic.zip" \
  --stats-zip "$snapshot/MEGA_neonsportz_stats.zip" \
  --elo-csv "$snapshot/mega_elo.csv" \
  --users-csv "$snapshot/MEGA_users.csv" \
  --season-index 0 --elo-source-week 15
```

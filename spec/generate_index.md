# Root index generator

[generate_index.py](../scripts/generate_index.py) writes the repository's [index.html](../index.html). The pipeline runs it after preparing browser data. It renders the current week, progress and scores alongside grouped navigation. It never runs analytics. The `team` query selects the next unplayed regular-season game, skipping byes. Matchup also receives the opponent.

## Link selection

- The [site inventory](../docs/site_manifest.json) declares eligible pages under `docs/`. A page must exist and satisfy its feature, season and regular-season conditions.
- Page entries supply `title`, `description`, `section` and `order`. The `requiresFinalWeek` flag hides the simulator until earlier games are complete and the schedule is valid. Its direct URL checks the same rule.
- `requiresData` lists logical keys in the [browser manifest](../docs/data/data_manifest.json). `requires` lists files verified by hash against the [build manifest](../output/build_manifest.json) for the current snapshot.
- The [active import](../docs/data/import_metadata.json) supplies season, phase and ELO labels. The generator also adds direct reference links and the registered season archive link when available.
- Without the core team, game or player CSV, the landing page shows the awaiting-data message. Before regular-season results, result-dependent pages remain hidden.

## Verification

Run `python3 -m unittest discover -s tests -p 'test_index_generation.py'` for isolated navigation tests. Run `python3 scripts/run_all.py --validate-only` to validate integration without publishing. For a refreshed local publication use the [full runner](orchestration.md) so the generated page and its hash stay together. The standalone `python3 scripts/generate_index.py` rewrites only the page.

# Retired roster editors · 19 December 2026

Roster Cap Tool and Depth Chart were retired from the active site at the league owner's request. Roster Power Rankings, its charts and team CSV exports continue to be maintained. The cap projection tests have six unresolved assertions in scenarios B/C/D. The archived results should not guide contract decisions.

`source.zip` contains the original editors, storage modules, cap helpers and tests at their repository-relative paths. The original shared files and harness configuration are copies identified by `sharedCopies` in `manifest.json`. Every entry was checked byte-for-byte before removal. The manifest records SHA-256 values and the snapshot ID.

For inspection, unpack in a separate directory. For an isolated restoration, supply matching `MEGA_teams.csv`, `MEGA_players.csv`, `docs/data/import_metadata.json` and `docs/data/data_manifest.json` from the identified snapshot. Serve the extracted root on a separate local origin. Run `node scripts/tests/test_cap_tool.mjs` there to reproduce the known failures. Do not copy the historical harness over a working checkout.

No league exports or browser storage are bundled. Existing scenarios stay on the original browser origin. Restoring source alone cannot recover local edits.

"""Isolated ZIP validation and transactional activation checks."""

import csv
import io
import json
import os
from pathlib import Path
import tempfile
import zipfile
import unittest
from unittest.mock import patch

from scripts.validate_import import BASIC_FILES, STATS_FILES, activate_snapshot, main, validate_snapshot
from scripts.cycle_context import CycleContext
from mega.inputs.games import apply_force_win_corrections


def csv_bytes(fields, rows):
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=fields, lineterminator="\r\n")
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue().encode("utf-8")


def make_export_zips(directory: Path):
    basic = {
        "MEGA_teams.csv": csv_bytes(
            ["displayName", "userName", "seasonIndex", "weekIndex", "calendarYear"],
            [{"displayName": "Alpha", "userName": "alpha-user", "seasonIndex": 0, "weekIndex": 12, "calendarYear": 2026},
             {"displayName": "Beta", "userName": "beta-user", "seasonIndex": 0, "weekIndex": 12, "calendarYear": 2026}],
        ),
        "MEGA_games.csv": csv_bytes(
            ["id", "gameId", "homeTeam", "awayTeam", "homeScore", "awayScore", "status", "seasonIndex", "stageIndex", "weekIndex", "home_fw", "away_fw", "is_superseded"],
            [{"id": "1", "home_fw": "False", "away_fw": "False", "is_superseded": "False", "gameId": "g1", "homeTeam": "Alpha", "awayTeam": "Beta", "homeScore": 10, "awayScore": 7,
              "status": 2, "seasonIndex": 0, "stageIndex": 1, "weekIndex": 0}],
        ),
        "MEGA_players.csv": csv_bytes(
            ["id", "rosterId", "team", "fullName", "position"],
            [{"id": "p1", "rosterId": "r1", "team": "AA", "fullName": "Player One", "position": "QB"}],
        ),
        "MEGA_rankings.csv": csv_bytes(
            ["team", "seasonIndex", "stageIndex", "weekIndex", "rank"],
            [{"team": "Alpha", "seasonIndex": 0, "stageIndex": 1, "weekIndex": 12, "rank": 1},
             {"team": "Beta", "seasonIndex": 0, "stageIndex": 1, "weekIndex": 12, "rank": 2}],
        ),
        "MEGA_draft.csv": csv_bytes(["Year", "Round", "Pick"], [{"Year": 2026, "Round": 1, "Pick": 1}]),
        "MEGA_trades.csv": csv_bytes(["tradeId", "teamA", "teamB"], []),
    }
    stats = {}
    for name, required in STATS_FILES.items():
        fields = sorted(required)
        row = {field: "" for field in fields}
        row["team__displayName"] = "Alpha"
        row["player__rosterId"] = "r1"
        row["gamesPlayed"] = "1"
        stats[name] = csv_bytes(fields, [row])
    stats["MEGA_passing.csv"] = csv_bytes(
        sorted(STATS_FILES["MEGA_passing.csv"]),
        [{"player__rosterId": "r1", "team__displayName": "Alpha", "gamesPlayed": "1", "passTotalYds": "100"}],
    )

    basic_zip = directory / "basic.zip"
    stats_zip = directory / "stats.zip"
    with zipfile.ZipFile(basic_zip, "w") as archive:
        for name, data in basic.items():
            archive.writestr(f"export/{name}", data)
    with zipfile.ZipFile(stats_zip, "w") as archive:
        for name, data in stats.items():
            archive.writestr(f"export/{name}", data)
    elo = directory / "mega_elo.csv"
    elo.write_bytes(csv_bytes(["#", "Team", "GM", "Week 8+", "Week 12+"],
                              [{"#": 1, "Team": "Alpha", "GM": "GM A", "Week 8+": 1000, "Week 12+": 1200},
                               {"#": 2, "Team": "Beta", "GM": "GM B", "Week 8+": 1001, "Week 12+": 1201}]))
    users = directory / "MEGA_users.csv"
    users.write_bytes(csv_bytes(["Team", "GM", "neonsportzUserName", "sourceWeek"],
                                [{"Team": "Alpha", "GM": "GM A", "neonsportzUserName": "alpha-user", "sourceWeek": 8},
                                 {"Team": "Beta", "GM": "GM B", "neonsportzUserName": "beta-user", "sourceWeek": 8}]))
    return basic_zip, stats_zip, elo, users


class ImportValidationTests(unittest.TestCase):
    def test_invalid_regular_season_games_are_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            args = make_export_zips(Path(temp))
            with zipfile.ZipFile(args[0]) as archive:
                files = {name: archive.read(name) for name in archive.namelist()}
            name = "export/MEGA_games.csv"
            game = next(csv.DictReader(io.StringIO(files[name].decode())))
            for changes, error in [
                ({"homeScore": ""}, "homeScore"),
                ({"awayScore": "-1"}, "awayScore"),
                ({"status": "99"}, "status"),
                ({"gameId": "g2"}, "Duplicate NeonSportz game id"),
                ({"awayTeam": "Alpha"}, "identical teams"),
                ({"away_fw": "True"}, "Force Win"),
                ({"home_fw": "True", "awayScore": "10"}, "Force Win"),
            ]:
                with self.subTest(changes=changes):
                    rows = [dict(game, **changes)]
                    if "gameId" in changes:
                        rows.insert(0, game)
                    files[name] = csv_bytes(list(game), rows)
                    with zipfile.ZipFile(args[0], "w") as archive:
                        for path, data in files.items():
                            archive.writestr(path, data)
                    with self.assertRaisesRegex(ValueError, error):
                        validate_snapshot(*args, season_index=0, elo_source_week=8)

    def test_interrupt_during_activation_restores_old_files(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            working, metadata = validate_snapshot(*make_export_zips(root), season_index=0, elo_source_week=8)
            old = root / "MEGA_teams.csv"
            old.write_bytes(b"old")
            replace = os.replace

            def interrupt(source, target):
                replace(source, target)
                if target.name == "MEGA_games.csv":
                    raise KeyboardInterrupt

            with patch("os.replace", interrupt), self.assertRaises(KeyboardInterrupt):
                activate_snapshot(root, working, metadata)
            self.assertEqual(old.read_bytes(), b"old")
            self.assertFalse((root / "MEGA_games.csv").exists())
            self.assertFalse(list(root.glob(".mega-rollback-*")))

    def test_confirmed_force_wins(self):
        titans = dict(id="45554641", seasonIndex="1", stageIndex="1", weekIndex="4",
                      homeTeam="Titans", awayTeam="Colts", homeScore="20", awayScore="35",
                      status="2", is_superseded="False", home_fw="False", away_fw="False")
        steelers = dict(titans, id="45554642", homeTeam="Steelers", awayTeam="Ravens",
                        homeScore="35", awayScore="11")
        dolphins = dict(titans, id="45554606", weekIndex="2", awayTeam="Dolphins",
                        homeScore="6", awayScore="47")
        with self.assertRaisesRegex(ValueError, "Unexpected"):
            apply_force_win_corrections([dict(dolphins, weekIndex="4")])
        self.assertEqual(apply_force_win_corrections([dolphins]), {"45554606": "away_fw"})
        self.assertEqual(dolphins["away_fw"], "True")
        rematch = dict(titans, id="other", weekIndex="10")
        old = dict(titans, is_superseded="True")
        rows = [titans, steelers, rematch, old]
        self.assertEqual(apply_force_win_corrections(rows),
                         {"45554641": "away_fw", "45554642": "home_fw"})
        self.assertEqual([r["away_fw"] for r in rows], ["True", "False", "False", "False"])
        self.assertEqual(steelers["home_fw"], "True")
        self.assertEqual(apply_force_win_corrections(rows), {})
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            apply_force_win_corrections([dict(titans, homeScore="42")])

    def test_blank_username_must_match_team_export(self):
        with tempfile.TemporaryDirectory() as temp:
            basic_zip, stats_zip, elo, users = make_export_zips(Path(temp))
            args = (basic_zip, stats_zip, elo, users)
            users.write_bytes(users.read_bytes().replace(b"alpha-user", b""))
            with self.assertRaisesRegex(ValueError, "username for Alpha does not match"):
                validate_snapshot(*args, season_index=0, elo_source_week=8)
            with zipfile.ZipFile(basic_zip) as archive:
                files = {name: archive.read(name) for name in archive.namelist()}
            team_file = next(name for name in files if name.endswith("/MEGA_teams.csv"))
            files[team_file] = files[team_file].replace(b"alpha-user", b"")
            with zipfile.ZipFile(basic_zip, "w") as archive:
                for name, data in files.items():
                    archive.writestr(name, data)
            validate_snapshot(*args, season_index=0, elo_source_week=8)

    def test_next_scheduled_week_includes_unplayed_games_in_current_week(self):
        with tempfile.TemporaryDirectory() as temp:
            basic_zip, stats_zip, elo, users = make_export_zips(Path(temp))
            with zipfile.ZipFile(basic_zip) as archive:
                files = {name: archive.read(name) for name in archive.namelist()}
            name = "export/MEGA_games.csv"
            rows = list(csv.DictReader(io.StringIO(files[name].decode("utf-8"))))
            rows[0]["weekIndex"] = "12"
            pending = dict(rows[0], id="2", gameId="g2", status="1")
            rows.append(pending)
            files[name] = csv_bytes(list(rows[0]), rows)
            with zipfile.ZipFile(basic_zip, "w") as archive:
                for name, data in files.items():
                    archive.writestr(name, data)
            working, metadata = validate_snapshot(basic_zip, stats_zip, elo, users, season_index=0, elo_source_week=8)
            for path, data in working.items():
                (Path(temp) / path).write_bytes(data)
            self.assertEqual(metadata["completedThroughWeek"], 13)
            self.assertEqual(metadata["nextScheduledWeek"], 13)
            self.assertEqual(CycleContext.from_metadata(metadata, Path(temp)).next_scheduled_week, 13)

    def test_completed_games_in_current_export_week_are_valid(self):
        with tempfile.TemporaryDirectory() as temp:
            basic_zip, stats_zip, elo, users = make_export_zips(Path(temp))
            with zipfile.ZipFile(basic_zip) as archive:
                files = {name: archive.read(name) for name in archive.namelist()}
            name = "export/MEGA_games.csv"
            rows = list(csv.DictReader(io.StringIO(files[name].decode("utf-8"))))
            rows[0]["weekIndex"] = "12"
            files[name] = csv_bytes(list(rows[0]), rows)
            with zipfile.ZipFile(basic_zip, "w") as archive:
                for name, data in files.items():
                    archive.writestr(name, data)
            _, metadata = validate_snapshot(basic_zip, stats_zip, elo, users, season_index=0, elo_source_week=8)
            self.assertEqual(metadata["completedThroughWeek"], 13)
            self.assertEqual(metadata["exportWeekIndex"], 12)
            metadata["completedThroughWeek"] = 14
            metadata["nextScheduledWeek"] = 15
            with self.assertRaisesRegex(ValueError, "exported display week"):
                CycleContext.from_metadata(metadata, Path(temp))

    def test_wild_card_results_do_not_advance_regular_season_metadata(self):
        with tempfile.TemporaryDirectory() as temp:
            basic_zip, stats_zip, elo, users = make_export_zips(Path(temp))
            with zipfile.ZipFile(basic_zip) as archive:
                files = {name: archive.read(name) for name in archive.namelist()}
            for name in ("MEGA_teams.csv", "MEGA_rankings.csv", "MEGA_games.csv"):
                path = f"export/{name}"
                rows = list(csv.DictReader(io.StringIO(files[path].decode("utf-8"))))
                for row in rows:
                    row["weekIndex"] = "17" if name == "MEGA_games.csv" else "18"
                if name == "MEGA_games.csv":
                    rows.append(dict(rows[0], id="2", gameId="g2", weekIndex="18"))
                files[path] = csv_bytes(list(rows[0]), rows)
            with zipfile.ZipFile(basic_zip, "w") as archive:
                for name, data in files.items():
                    archive.writestr(name, data)

            working, metadata = validate_snapshot(basic_zip, stats_zip, elo, users, season_index=0, elo_source_week=8)
            self.assertEqual(metadata["completedThroughWeek"], 18)
            self.assertEqual(metadata["nextScheduledWeek"], 19)
            self.assertEqual(len(list(csv.DictReader(io.StringIO(working["MEGA_games.csv"].decode())))), 2)

    def test_valid_fixture_creates_separate_source_and_working_hashes(self):
        with tempfile.TemporaryDirectory() as temp:
            basic_zip, stats_zip, elo, users = make_export_zips(Path(temp))
            working, metadata = validate_snapshot(basic_zip, stats_zip, elo, users, season_index=0, elo_source_week=8)
            self.assertEqual(len(working), len(BASIC_FILES) + len(STATS_FILES) + 2)
            self.assertEqual(metadata["completedThroughWeek"], 1)
            self.assertEqual(metadata["exportWeekIndex"], 12)
            self.assertNotEqual(metadata["inputs"][0]["sourceSha256"], "")
            self.assertNotEqual(metadata["inputs"][0]["workingSha256"], "")
            self.assertEqual(metadata["hashContractVersion"], 3)
            with zipfile.ZipFile(basic_zip) as archive:
                self.assertNotIn("MEGA_users.csv", [Path(name).name for name in archive.namelist()])
            self.assertEqual(metadata["independentSourceFiles"]["usersCsv"]["path"], "MEGA_users.csv")
            self.assertIn("Week 12+", working["mega_elo.csv"].decode("utf-8"))

    def test_season_opening_import_accepts_only_genuinely_empty_regular_season_stats(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            basic_zip, stats_zip, elo, users = make_export_zips(root)
            with zipfile.ZipFile(stats_zip, "w"):
                pass
            with self.assertRaisesRegex(ValueError, "empty despite completed"):
                validate_snapshot(basic_zip, stats_zip, elo, users, season_index=0, elo_source_week=8)

            with zipfile.ZipFile(basic_zip) as archive:
                files = {name: archive.read(name) for name in archive.namelist()}
            for name in ("MEGA_games.csv", "MEGA_rankings.csv"):
                path = f"export/{name}"
                rows = list(csv.DictReader(io.StringIO(files[path].decode())))
                for row in rows:
                    if name == "MEGA_games.csv":
                        row.update(status="1", homeScore="0", awayScore="0")
                    else:
                        row["stageIndex"] = "0"
                files[path] = csv_bytes(list(rows[0]), rows)
            with zipfile.ZipFile(basic_zip, "w") as archive:
                for name, data in files.items():
                    archive.writestr(name, data)

            stale_stats = root / "MEGA_passing.csv"
            stale_stats.write_text("prior-season statistics")
            working, metadata = validate_snapshot(basic_zip, stats_zip, elo, users, season_index=0, elo_source_week=8)
            self.assertEqual(metadata["completedThroughWeek"], 0)
            self.assertFalse(working.keys() & STATS_FILES.keys())
            activate_snapshot(root, working, metadata)
            self.assertFalse(stale_stats.exists())

    def test_invalid_import_does_not_change_active_files(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            basic_zip = root / "bad-basic.zip"
            stats_zip = root / "bad-stats.zip"
            with zipfile.ZipFile(basic_zip, "w") as archive:
                archive.writestr("MEGA_teams.csv", "displayName,seasonIndex\nAlpha,0\n")
            with zipfile.ZipFile(stats_zip, "w") as archive:
                archive.writestr("MEGA_passing.csv", "team__displayName\nAlpha\n")
            elo = root / "elo.csv"
            elo.write_text("Team,GM,Week 8+\nAlpha,GM A,1000\n", encoding="utf-8")
            (root / "MEGA_teams.csv").write_text("keep active\n", encoding="utf-8")

            users = root / "users.csv"
            users.write_text("Team,GM,neonsportzUserName,sourceWeek\nAlpha,GM A,alpha-user,8\n", encoding="utf-8")
            result = main(["--basic-info-zip", str(basic_zip), "--stats-zip", str(stats_zip),
                           "--elo-csv", str(elo), "--users-csv", str(users), "--season-index", "0", "--elo-source-week", "8",
                           "--root", str(root), "--activate"])

            self.assertEqual(result, 1)
            self.assertEqual((root / "MEGA_teams.csv").read_text(encoding="utf-8"), "keep active\n")
            self.assertFalse((root / "MEGA_players.csv").exists())

    def test_activation_writes_hash_checked_cycle_metadata(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            basic_zip, stats_zip, elo, users = make_export_zips(root)
            working, metadata = validate_snapshot(basic_zip, stats_zip, elo, users, season_index=0, elo_source_week=8)
            activate_snapshot(root, working, metadata)
            active_metadata = root / "docs" / "data" / "import_metadata.json"
            context = CycleContext.from_file(active_metadata, root)
            self.assertEqual(context.csv_season_index, 0)
            self.assertEqual(context.display_season, 1)
            self.assertEqual(context.elo_source_week, 8)
            self.assertEqual(context.completed_through_week, 1)
            self.assertEqual(context.snapshot_id, metadata["snapshotId"][:16])

    def test_declared_week_flows_from_multi_column_import_to_both_playoff_loaders(self):
        from scripts.calc_playoff_probabilities import load_data
        from scripts.playoff_race_table import load_elo_data as load_table_elo
        from scripts.run_utils import publish_browser_data

        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            basic_zip, stats_zip, elo, users = make_export_zips(base)
            working, metadata = validate_snapshot(
                basic_zip, stats_zip, elo, users, season_index=0, elo_source_week=8
            )
            active = base / "active"
            active.mkdir()
            activate_snapshot(active, working, metadata)
            output = active / "output"
            output.mkdir()
            performance = output / 'performance'
            performance.mkdir()
            (performance / 'teams.csv').write_text('displayName\nAlpha\n', encoding='utf-8')
            (performance / 'games.csv').write_text('id\n1\n', encoding='utf-8')
            (performance / 'manifest.json').write_text('{}', encoding='utf-8')
            with (output / "ranked_sos_by_conference.csv").open("w", newline="", encoding="utf-8") as stream:
                writer = csv.DictWriter(stream, fieldnames=["team", "past_ranked_sos_avg"])
                writer.writeheader()
                writer.writerows([
                    {"team": "Alpha", "past_ranked_sos_avg": "0.5"},
                    {"team": "Beta", "past_ranked_sos_avg": "0.5"},
                ])
            for name in (
                "team_aggregated_stats.csv", "team_player_usage.csv", "team_rankings_stats.csv",
                "player_team_stints.csv", "traded_players_report.csv", "power_rankings_roster.csv",
            ):
                (output / name).write_text("team\nAlpha\n", encoding="utf-8")
            (output / "player_moves.json").write_text("{}", encoding="utf-8")
            (output / "playoff_probabilities.json").write_text("{}", encoding="utf-8")
            sos_dir = output / "sos"
            sos_dir.mkdir()
            (sos_dir / "season1_elo.csv").write_text("team\nAlpha\n", encoding="utf-8")
            schedule_dir = output / "schedules" / "season1"
            schedule_dir.mkdir(parents=True)
            (schedule_dir / "all_schedules.json").write_text("{}", encoding="utf-8")
            publish_browser_data(0, root=active)

            with (active / "docs/data/current_elo.csv").open(newline="", encoding="utf-8") as stream:
                browser_rows = list(csv.DictReader(stream))
            self.assertEqual([row["ELO"] for row in browser_rows], ["1000", "1001"])
            self.assertEqual([row["sourceWeek"] for row in browser_rows], ["8", "8"])
            self.assertIn("Week 12+", (active / "docs/data/mega_elo.csv").read_text(encoding="utf-8"))
            browser_manifest = json.loads((active / "docs/data/data_manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(browser_manifest["snapshotId"], metadata["snapshotId"][:16])
            self.assertEqual(browser_manifest["data"]["players"], "../../MEGA_players.csv")
            self.assertEqual(browser_manifest["data"]["elo"], "current_elo.csv")

            previous = Path.cwd()
            try:
                os.chdir(active)
                teams_info, _, _ = load_data(season_index=0)
            finally:
                os.chdir(previous)

            self.assertEqual(teams_info["Alpha"]["elo"], 1000.0)
            self.assertEqual(teams_info["Beta"]["elo"], 1001.0)
            self.assertEqual(load_table_elo(root=active, season_index=0), {
                "alpha": 1000.0,
                "beta": 1001.0,
            })

    def test_nonfinite_and_nonnumeric_elo_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            basic_zip, stats_zip, elo, users = make_export_zips(root)
            for value in ("NaN", "Infinity", "not-a-number"):
                elo.write_bytes(csv_bytes(["#", "Team", "GM", "Week 8+"],
                                          [{"#": 1, "Team": "Alpha", "GM": "GM A", "Week 8+": value},
                                           {"#": 2, "Team": "Beta", "GM": "GM B", "Week 8+": 1001}]))
                with self.subTest(value=value), self.assertRaisesRegex(ValueError, "ELO row"):
                    validate_snapshot(basic_zip, stats_zip, elo, users, season_index=0, elo_source_week=8)

                active = root / "active"
                active.mkdir(exist_ok=True)
                (active / "MEGA_teams.csv").write_text("leave active bytes untouched\n", encoding="utf-8")
                result = main(["--basic-info-zip", str(basic_zip), "--stats-zip", str(stats_zip),
                               "--elo-csv", str(elo), "--users-csv", str(users), "--season-index", "0",
                               "--elo-source-week", "8", "--root", str(active), "--activate"])
                self.assertEqual(result, 1)
                self.assertEqual((active / "MEGA_teams.csv").read_text(encoding="utf-8"),
                                 "leave active bytes untouched\n")
                self.assertFalse((active / "docs" / "data" / "import_metadata.json").exists())

    def test_source_week_after_export_fails_cycle_preflight(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            basic_zip, stats_zip, elo, users = make_export_zips(root)
            elo.write_bytes(csv_bytes(["#", "Team", "GM", "Week 8+", "Week 13+"],
                                      [{"#": 1, "Team": "Alpha", "GM": "GM A", "Week 8+": 1000, "Week 13+": 1100},
                                       {"#": 2, "Team": "Beta", "GM": "GM B", "Week 8+": 1001, "Week 13+": 1101}]))
            users.write_bytes(csv_bytes(["Team", "GM", "neonsportzUserName", "sourceWeek"],
                                        [{"Team": "Alpha", "GM": "GM A", "neonsportzUserName": "alpha-user", "sourceWeek": 13},
                                         {"Team": "Beta", "GM": "GM B", "neonsportzUserName": "beta-user", "sourceWeek": 13}]))
            with self.assertRaisesRegex(ValueError, "ELO source week cannot be later"):
                validate_snapshot(basic_zip, stats_zip, elo, users, season_index=0, elo_source_week=13)

    def test_inconsistent_cycle_metadata_is_rejected_before_activation(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            basic_zip, stats_zip, elo, users = make_export_zips(root)
            working, metadata = validate_snapshot(basic_zip, stats_zip, elo, users, season_index=0, elo_source_week=8)
            (root / "MEGA_teams.csv").write_text("leave this untouched\n", encoding="utf-8")
            metadata["eloSourceWeek"] = 13
            with self.assertRaisesRegex(ValueError, "ELO source week cannot be later"):
                activate_snapshot(root, working, metadata)
            self.assertEqual((root / "MEGA_teams.csv").read_text(encoding="utf-8"), "leave this untouched\n")
            self.assertFalse((root / "docs" / "data" / "import_metadata.json").exists())

    def test_canonical_hash_accepts_lf_and_crlf_but_rejects_content_edits(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            basic_zip, stats_zip, elo, users = make_export_zips(base)
            working, metadata = validate_snapshot(basic_zip, stats_zip, elo, users, season_index=0, elo_source_week=8)
            lf_root = base / "lf"
            crlf_root = base / "crlf"
            for root in (lf_root, crlf_root):
                root.mkdir()
                for name, data in working.items():
                    target_data = data if root == lf_root else data.replace(b"\n", b"\r\n")
                    (root / name).parent.mkdir(parents=True, exist_ok=True)
                    (root / name).write_bytes(target_data)
                metadata_path = root / "docs" / "data" / "import_metadata.json"
                metadata_path.parent.mkdir(parents=True, exist_ok=True)
                metadata_path.write_text(json.dumps(metadata), encoding="utf-8")
            self.assertEqual(CycleContext.from_file(lf_root / "docs/data/import_metadata.json", lf_root).snapshot_id,
                             CycleContext.from_file(crlf_root / "docs/data/import_metadata.json", crlf_root).snapshot_id)
            (crlf_root / "MEGA_teams.csv").write_bytes((crlf_root / "MEGA_teams.csv").read_bytes().replace(b"Alpha", b"Omega", 1))
            with self.assertRaisesRegex(ValueError, "Canonical-file hash mismatch"):
                CycleContext.from_file(crlf_root / "docs/data/import_metadata.json", crlf_root)


if __name__ == "__main__":
    unittest.main()

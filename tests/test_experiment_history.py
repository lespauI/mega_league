"""Fixture-based checks for snapshot persistence and the offline history view."""

import copy
import csv
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from mega.experiments.history import build_report, build_snapshot, load_snapshots, render_html, store_snapshot


def write_csv(path: Path, fields: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


class HistoryExperimentTests(unittest.TestCase):
    def fixture(self, root: Path) -> Path:
        (root / "docs/data").mkdir(parents=True)
        team_fields = ["displayName", "teamName", "abbrName", "conferenceName", "divName",
                       "seasonIndex", "stageIndex", "weekIndex", "totalWins", "totalLosses",
                       "totalTies", "winPct", "rank", "seed"]
        write_csv(root / "MEGA_teams.csv", team_fields, [
            {"displayName": "Alpha", "teamName": "Alpha", "abbrName": "ALP", "conferenceName": "AFC",
             "divName": "AFC East", "seasonIndex": 0, "stageIndex": 1, "weekIndex": 0,
             "totalWins": 1, "totalLosses": 0, "totalTies": 1, "winPct": 0.75, "rank": 1, "seed": 1},
            {"displayName": "Beta", "teamName": "Beta", "abbrName": "BET", "conferenceName": "NFC",
             "divName": "NFC East", "seasonIndex": 0, "stageIndex": 1, "weekIndex": 0,
             "totalWins": 0, "totalLosses": 1, "totalTies": 1, "winPct": 0.25, "rank": 2, "seed": 2},
        ])
        player_fields = ["id", "team", "fullName", "position", "playerBestOvr", "playerSchemeOvr",
                         "teamSchemeOvr", "isActive", "isOnIR", "isOnPracticeSquad", "isFreeAgent", "isRetired"]
        write_csv(root / "MEGA_players.csv", player_fields, [
            {"id": "p1", "team": "Alpha", "fullName": "A Player", "position": "QB", "playerBestOvr": 90,
             "playerSchemeOvr": 88, "teamSchemeOvr": 85, "isActive": "True"},
            {"id": "p2", "team": "Beta", "fullName": "B Player", "position": "WR", "playerBestOvr": 80,
             "playerSchemeOvr": 79, "teamSchemeOvr": 78, "isActive": "True"},
        ])
        write_csv(root / "mega_elo.csv", ["#", "Team", "Week 0+"], [
            {"#": 1, "Team": "Alpha", "Week 0+": 1010}, {"#": 2, "Team": "Beta", "Week 0+": 990},
        ])
        game_fields = ["id", "gameId", "seasonIndex", "stageIndex", "weekIndex", "status", "homeTeam",
                       "awayTeam", "homeScore", "awayScore", "home_fw", "away_fw", "is_superseded"]
        common = {"seasonIndex": 0, "stageIndex": 1, "weekIndex": 0, "awayTeam": "Beta",
                  "homeTeam": "Alpha", "away_fw": "False", "is_superseded": "False"}
        write_csv(root / "MEGA_games.csv", game_fields, [
            dict(common, id="g1", gameId="1", status=2, homeScore=14, awayScore=14, home_fw="False"),
            dict(common, id="g2", gameId="2", status=3, homeScore=7, awayScore=0, home_fw="True"),
            dict(common, id="g2-old", gameId="2", status=2, homeScore=0, awayScore=35,
                 home_fw="False", is_superseded="True"),
            dict(common, id="g3", gameId="3", status=1, homeScore=0, awayScore=0, home_fw="False"),
        ])
        write_csv(root / "output/power_rankings_roster.csv",
                  ["team_abbrev", "team_name", "overall_score", "overall_rank", "off_pass_score",
                   "off_run_score", "def_cover_score", "def_pass_rush_score", "def_run_score"], [
                      {"team_abbrev": "ALP", "team_name": "Alpha", "overall_score": 60,
                       "overall_rank": 1, "off_pass_score": 61, "off_run_score": 62, "def_cover_score": 63,
                       "def_pass_rush_score": 64, "def_run_score": 65},
                      {"team_abbrev": "BET", "team_name": "Beta", "overall_score": 50,
                       "overall_rank": 2, "off_pass_score": 51, "off_run_score": 52, "def_cover_score": 53,
                       "def_pass_rush_score": 54, "def_run_score": 55},
                  ])
        (root / "output/playoff_probabilities.json").write_text(json.dumps({
            "Alpha": {"playoff_probability": 42.5, "division_win_probability": 12.5, "bye_probability": 1.0},
            "Beta": {"playoff_probability": 22.0, "division_win_probability": 8.0, "bye_probability": 0.5},
        }), encoding="utf-8")
        input_paths = ["MEGA_teams.csv", "MEGA_players.csv", "mega_elo.csv", "MEGA_games.csv"]
        inputs = []
        for name in input_paths:
            data = (root / name).read_bytes()
            digest = hashlib.sha256(data).hexdigest()
            canonical = hashlib.sha256(data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")).hexdigest()
            inputs.append({"path": name, "sourceSha256": digest, "workingSha256": digest,
                           "canonicalSha256": canonical})
        metadata = {"game": "Madden 27", "seasonIndex": 0, "seasonNumber": 1, "calendarYear": 2026,
                    "completedThroughWeek": 1, "exportStageIndex": 1, "exportWeekIndex": 0,
                    "nextScheduledWeek": 1, "eloSourceWeek": 0, "hashContractVersion": 3,
                    "hashNormalization": "newline-lf-v1", "snapshotId": "fixture-1", "inputs": inputs}
        (root / "docs/data/import_metadata.json").write_text(json.dumps(metadata), encoding="utf-8")
        artifacts = {}
        for name in ("output/playoff_probabilities.json", "output/power_rankings_roster.csv"):
            artifacts[name] = hashlib.sha256((root / name).read_bytes()).hexdigest()
        (root / "docs/data/build_manifest.json").write_text(json.dumps({
            "snapshotId": "fixture-1", "complete": True, "artifacts": artifacts,
        }), encoding="utf-8")
        return root

    def test_build_snapshot_records_current_values_and_partial_week(self):
        with tempfile.TemporaryDirectory() as temporary:
            snapshot = build_snapshot(self.fixture(Path(temporary)))
        alpha, beta = snapshot["rows"]
        self.assertEqual(snapshot["snapshotId"], "fixture-1")
        self.assertEqual(snapshot["weekCompleteness"], {
            "scheduledGames": 3, "completedGames": 2, "forceWinGames": 1, "complete": False, "sampleSize": 2,
        })
        self.assertEqual(alpha["record"], {"wins": 1, "losses": 0, "ties": 1, "winPct": 0.75})
        self.assertEqual(alpha["standing"], {"rank": 1, "seed": 1})
        self.assertEqual(alpha["sampleSize"], 2)
        self.assertEqual(alpha["playerRatings"][0]["bestOvr"], 90)
        self.assertEqual(beta["elo"], 990)

    def test_zero_scheduled_games_has_no_coverage_division(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = self.fixture(Path(temporary))
            write_csv(root / "MEGA_games.csv", ["id", "gameId", "seasonIndex", "stageIndex", "weekIndex", "status",
                                                "homeTeam", "awayTeam", "homeScore", "awayScore", "home_fw",
                                                "away_fw", "is_superseded"], [])
            metadata_path = root / "docs/data/import_metadata.json"
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
            data = (root / "MEGA_games.csv").read_bytes()
            digest = hashlib.sha256(data).hexdigest()
            canonical = hashlib.sha256(data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")).hexdigest()
            metadata["inputs"][-1].update(sourceSha256=digest, workingSha256=digest, canonicalSha256=canonical)
            metadata_path.write_text(json.dumps(metadata), encoding="utf-8")
            snapshot = build_snapshot(root)
            html = render_html({**snapshot, "versions": [snapshot]})
        self.assertEqual(snapshot["weekCompleteness"]["scheduledGames"], 0)
        self.assertEqual(snapshot["weekCompleteness"]["completedGames"], 0)
        self.assertFalse(snapshot["weekCompleteness"]["complete"])
        self.assertIn("Покрытие недели не определено", html)
        self.assertIn("нет игр", html)

    def test_idempotent_save_and_same_week_versions_coexist(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            snapshot = build_snapshot(self.fixture(root / "league"))
            history = root / "history"
            first, created = store_snapshot(history, snapshot)
            repeated, repeated_created = store_snapshot(history, snapshot)
            alternate = copy.deepcopy(snapshot)
            alternate["snapshotId"] = "fixture-2"
            alternate["historyKey"] = alternate["historyKey"].replace("fixture-1", "fixture-2")
            alternate["rows"][0]["elo"] = 1011
            second, second_created = store_snapshot(history, alternate)
            versions = load_snapshots(history)
            self.assertTrue(created)
            self.assertFalse(repeated_created)
            self.assertEqual(first["observedAt"], repeated["observedAt"])
            self.assertTrue(second_created)
            self.assertEqual(len(versions), 2)
            self.assertEqual({row["weekIndex"] for row in versions}, {0})

    def test_conflicting_snapshot_does_not_replace_existing_file(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            snapshot = build_snapshot(self.fixture(root / "league"))
            history = root / "history"
            store_snapshot(history, snapshot)
            target = next(history.rglob("*.snapshot.json"))
            original = target.read_bytes()
            conflicting = copy.deepcopy(snapshot)
            conflicting["rows"][0]["elo"] = 9999
            with self.assertRaisesRegex(ValueError, "History conflict"):
                store_snapshot(history, conflicting)
            self.assertEqual(target.read_bytes(), original)

    def test_failed_atomic_link_leaves_no_partial_history_file(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            snapshot = build_snapshot(self.fixture(root / "league"))
            history = root / "history"
            with patch("mega.experiments.history.os.link", side_effect=OSError("fixture write failure")):
                with self.assertRaisesRegex(OSError, "fixture write failure"):
                    store_snapshot(history, snapshot)
            self.assertEqual(list(history.rglob("*.snapshot.json")), [])
            self.assertEqual(list(history.rglob("*.tmp")), [])

    def test_report_contains_two_version_selectors_and_writes_standalone_files(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            league = self.fixture(root / "league")
            snapshot = build_snapshot(league)
            history = root / "history"
            store_snapshot(history, snapshot)
            alternate = copy.deepcopy(snapshot)
            alternate["snapshotId"] = "fixture-2"
            alternate["historyKey"] = alternate["historyKey"].replace("fixture-1", "fixture-2")
            store_snapshot(history, alternate)
            output = root / "preview"
            report = build_report(league, output, history)
            html = (output / "index.html").read_text(encoding="utf-8")
            json_report = json.loads((output / "report.json").read_text(encoding="utf-8"))
            self.assertEqual(len(report["versions"]), 2)
            self.assertTrue(report["historyStored"])
            self.assertEqual(json_report["feature"], "history")
            self.assertIn('id="version-a"', html)
            self.assertIn('id="version-b"', html)
            self.assertIn("team-filter", html)
            self.assertIn("Изменения рейтингов игроков", html)

    def test_snapshot_identity_cannot_escape_history_directory(self):
        with tempfile.TemporaryDirectory() as temporary:
            snapshot = build_snapshot(self.fixture(Path(temporary) / "league"))
            snapshot["edition"] = "../outside"
            with self.assertRaisesRegex(ValueError, "Unsafe edition"):
                store_snapshot(Path(temporary) / "history", snapshot)

    def test_stale_generated_artifact_hash_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = self.fixture(Path(temporary))
            with (root / "output/playoff_probabilities.json").open("a", encoding="utf-8") as stream:
                stream.write(" ")
            with self.assertRaisesRegex(ValueError, "hash mismatch"):
                build_snapshot(root)


if __name__ == "__main__":
    unittest.main()

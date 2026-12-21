"""Fixture contracts for the standalone MEGA Weekly experiment."""

import csv
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from mega.experiments.weekly.__main__ import build_report, render_html, write_report
from mega.stats.performance import COUNTS


def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_csv(path, rows, fields):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


class WeeklyFixture(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.game_fields = (
            "id", "gameId", "homeTeam", "awayTeam", "homeScore", "awayScore", "seasonIndex",
            "stageIndex", "weekIndex", "status", "is_superseded", "home_fw", "away_fw",
        )
        self.games = [
            self.game("90", "Alpha", "Beta", 40, 30, season=0, week=16, status=3),
            self.game("100", "Alpha", "Beta", 20, 10, season=1, week=0, status=3),
            self.game("201", "Alpha", "Beta", 35, 20, season=1, week=1, status=2),
            self.game("202", "Gamma", "Delta", 0, 5, season=1, week=1, status=3, away_fw=True),
            self.game("203", "Gamma", "Alpha", 0, 0, season=1, week=1, status=1),
            self.game("204", "Beta", "Delta", 99, 1, season=1, week=1, status=3, superseded=True),
            self.game("301", "Beta", "Gamma", 0, 0, season=1, week=2, status=1),
        ]
        write_csv(self.root / "MEGA_games.csv", self.games, self.game_fields)
        write_csv(self.root / "MEGA_teams.csv", [
            {"displayName": name, "seasonIndex": "1"} for name in ("Alpha", "Beta", "Gamma", "Delta")
        ], ["displayName", "seasonIndex"])
        write_csv(self.root / "mega_elo.csv", [{"Team": "Alpha", "Week 0+": "1500"}], ["Team", "Week 0+"])
        metadata_inputs = []
        for name in ("MEGA_games.csv", "MEGA_teams.csv", "mega_elo.csv"):
            data = (self.root / name).read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n")
            metadata_inputs.append({"path": name, "sourceSha256": hashlib.sha256(data).hexdigest(),
                                    "workingSha256": hashlib.sha256(data).hexdigest(),
                                    "canonicalSha256": hashlib.sha256(data).hexdigest()})
        metadata = {
            "game": "Madden 27", "seasonIndex": 1, "seasonNumber": 2, "calendarYear": 2027,
            "completedThroughWeek": 2, "exportWeekIndex": 1, "nextScheduledWeek": 2, "eloSourceWeek": 0,
            "snapshotId": "fixture-snapshot", "hashContractVersion": 3,
            "hashNormalization": "newline-lf-v1", "inputs": metadata_inputs,
        }
        metadata_path = self.root / "docs/data/import_metadata.json"
        metadata_path.parent.mkdir(parents=True, exist_ok=True)
        metadata_path.write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")

        evidence_dir = self.root / "data/performance_evidence"
        game_dir = evidence_dir / "games"
        game_dir.mkdir(parents=True)
        evidence_hashes = {}
        for game in self.games:
            if game["seasonIndex"] != "1" or game["status"] not in {"2", "3", "4"} or game["is_superseded"] == "True":
                continue
            capture = self.capture(game)
            path = game_dir / f"{game['id']}.json"
            path.write_text(json.dumps(capture, indent=2) + "\n", encoding="utf-8")
            evidence_hashes[f"games/{game['id']}.json"] = file_hash(path)
        manifest = {
            "schemaVersion": 1, "csvSeasonIndex": 1, "calendarYear": 2027,
            "snapshotId": "fixture-snapshot",
            "inputHashes": {name: file_hash(self.root / name) for name in ("MEGA_games.csv", "MEGA_teams.csv")},
            "evidenceHashes": evidence_hashes,
        }
        (evidence_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    def tearDown(self):
        self.temporary.cleanup()

    @staticmethod
    def game(game_id, home, away, home_score, away_score, *, season, week, status, home_fw=False,
             away_fw=False, superseded=False):
        return {
            "id": game_id, "gameId": str(int(game_id) + 5000), "homeTeam": home, "awayTeam": away,
            "homeScore": str(home_score), "awayScore": str(away_score), "seasonIndex": str(season),
            "stageIndex": "1", "weekIndex": str(week), "status": str(status),
            "is_superseded": str(superseded), "home_fw": str(home_fw), "away_fw": str(away_fw),
        }

    def capture(self, game):
        game_id = game["id"]
        sides = {}
        for side in ("home", "away"):
            team = game[f"{side}Team"]
            stats = {"game": int(game_id), "weekIndex": int(game["weekIndex"]), "offTotalYds": 260,
                     "offPassYds": 170, "offRushYds": 90, "defTotalYds": 260,
                     "defPassYds": 170, "defRushYds": 90, "tODiff": 0, "id": int(game_id) + 1,
                     "statId": int(game_id) + 2, "seasonIndex": int(game["seasonIndex"]), "stageIndex": 1}
            players = {}
            if game_id in {"201", "202"} and side == "home":
                values = {"201": ("Weekly QB", "310", "15", "0", "0", "0"),
                          "202": ("Force QB", "999", "30", "10", "0", "0")} [game_id]
                name, pass_yards, rush_yards, catches, sacks, interceptions = values
                row_id = str(int(game_id) + 7000)
                players[row_id] = {
                    "id": int(row_id), "game": int(game_id), "playerId": row_id, "statId": row_id,
                    "team": team, "playerName": name, "position": "QB", "seasonIndex": 1,
                    "stageIndex": 1, "weekIndex": int(game["weekIndex"]), "game_is_superseded": False,
                    "passYds": pass_yards, "rushYds": rush_yards, "recYds": catches,
                    "defSacks": sacks, "defInts": interceptions,
                }
            sides[side] = {
                "team": team, "teamStats": stats, "players": players,
                "categories": {dataset: [] for dataset in COUNTS},
            }
        return {
            "sourceUrl": f"https://neonsportz.com/leagues/MEGA/games/{game_id}", "retrievedDate": "fixture",
            "acquisition": "api", "apiUrls": [],
            "game": {
                "pk": int(game_id), "homeScore": int(game["homeScore"]), "awayScore": int(game["awayScore"]),
                "weekIndex": int(game["weekIndex"]), "gameId": int(game["gameId"]), "stageIndex": 1,
                "seasonIndex": int(game["seasonIndex"]), "status": int(game["status"]), "simmed": False,
                "home_fw": game["home_fw"] == "True", "away_fw": game["away_fw"] == "True",
                "is_superseded": game["is_superseded"] == "True",
            },
            "sides": sides,
        }


class WeeklyReportTests(WeeklyFixture):
    def test_partial_week_keeps_official_force_win_and_excludes_it_from_heroes(self):
        report = build_report(self.root)
        self.assertEqual(report["period"]["scheduledGames"], 3)
        self.assertEqual(report["period"]["completedGames"], 2)
        self.assertFalse(report["period"]["complete"])
        results = [row for row in report["rows"] if row["kind"] == "result"]
        self.assertEqual({row["id"] for row in results}, {"result:201", "result:202"})
        self.assertTrue(next(row for row in results if row["id"] == "result:202")["forceWin"])
        pass_hero = next(row for row in report["rows"] if row["id"] == "hero:passYds")
        self.assertIn("Weekly QB", pass_hero["summary"])
        self.assertNotIn("Force QB", pass_hero["summary"])
        self.assertFalse(any(row["kind"] == "extra" for row in report["rows"]))

    def test_superseded_result_does_not_set_a_record_and_record_uses_prior_weeks(self):
        report = build_report(self.root)
        points = next(row for row in report["rows"] if row["id"] == "record:points")
        margin = next(row for row in report["rows"] if row["id"] == "record:margin")
        self.assertEqual(points["values"]["recordValue"], 40)
        self.assertEqual(points["values"]["previousValue"], 40)
        self.assertEqual(points["values"]["weekBest"], 35)
        self.assertEqual(margin["values"]["previousValue"], 10)
        self.assertEqual(margin["values"]["weekBest"], 15)
        self.assertIn("установила новый рекорд", margin["summary"])

    def test_matching_extra_report_is_included_and_wrong_snapshot_is_rejected(self):
        path = self.root / "extra.json"
        payload = {"feature": "awards", "schemaVersion": 1, "snapshotId": "fixture-snapshot",
                   "seasonIndex": 1, "weekIndex": 1,
                   "rows": [{"id": "mvp", "title": "MVP", "summary": "Weekly QB стал героем.", "score": 4, "sampleSize": 1}]}
        path.write_text(json.dumps(payload), encoding="utf-8")
        report = build_report(self.root, additional_reports=[path])
        extra = next(row for row in report["rows"] if row["kind"] == "extra")
        self.assertEqual(extra["values"], {"score": 4})
        self.assertIn("MVP", report["copyText"])
        payload["snapshotId"] = "wrong-snapshot"
        path.write_text(json.dumps(payload), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "snapshotId"):
            build_report(self.root, additional_reports=[path])
        payload["snapshotId"] = "fixture-snapshot"
        payload["weekIndex"] = 0
        path.write_text(json.dumps(payload), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "weekIndex"):
            build_report(self.root, additional_reports=[path])

    def test_outputs_are_autonomous_and_have_accessible_filters(self):
        output = self.root / ".cache/preview/weekly"
        report = write_report(self.root, output)
        self.assertTrue((output / "report.json").is_file())
        page = (output / "index.html").read_text(encoding="utf-8")
        self.assertIn('lang="ru"', page)
        self.assertIn('id="search" type="search"', page)
        self.assertIn('id="kind"', page)
        self.assertIn("--paper:#faf6ec", page)
        self.assertIn("data:image/png;base64,", page)
        self.assertIn('id="record-chart"', page)
        self.assertIn("Weekly QB", report["copyText"])
        self.assertNotIn("https://", page)


if __name__ == "__main__":
    unittest.main()

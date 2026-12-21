import csv
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from mega.experiments.form.__main__ import build_report, build_rows


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class FormExperimentTests(unittest.TestCase):
    def make_fixture(self, count=6, include_force_win=True, include_replacement=True):
        temporary = tempfile.TemporaryDirectory()
        root = Path(temporary.name)
        (root / "docs/data").mkdir(parents=True)
        evidence = root / "data/performance_evidence/games"
        evidence.mkdir(parents=True)
        metadata = {"snapshotId": "fixture-snapshot", "seasonIndex": 1, "exportWeekIndex": count - 1}
        metadata_path = root / "docs/data/import_metadata.json"
        metadata_path.write_text(json.dumps(metadata), encoding="utf-8")
        teams_path = root / "MEGA_teams.csv"
        with teams_path.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=["displayName", "abbrName", "seasonIndex"])
            writer.writeheader()
            writer.writerows([
                {"displayName": "Buccaneers", "abbrName": "TB", "seasonIndex": 1},
                {"displayName": "Jets", "abbrName": "NYJ", "seasonIndex": 1},
            ])
        game_fields = ["id", "gameId", "homeTeam", "awayTeam", "homeScore", "awayScore", "seasonIndex",
                       "stageIndex", "weekIndex", "status", "home_fw", "away_fw", "is_superseded"]
        all_rows = []
        current_count = count + int(include_force_win)
        for week in range(count):
            all_rows.append({"id": str(100 + week), "gameId": str(500 + week), "homeTeam": "Buccaneers",
                             "awayTeam": "Jets", "homeScore": (week + 1) * 10 if week != 1 else 20,
                             "awayScore": 20 if week == 1 else 0, "seasonIndex": 1, "stageIndex": 1,
                             "weekIndex": week, "status": 2, "home_fw": False, "away_fw": False,
                             "is_superseded": False})
        if include_force_win:
            all_rows.append({"id": "199", "gameId": "599", "homeTeam": "Buccaneers", "awayTeam": "Jets",
                             "homeScore": 0, "awayScore": 0, "seasonIndex": 1, "stageIndex": 1,
                             "weekIndex": count, "status": 2, "home_fw": True, "away_fw": False,
                             "is_superseded": False})
        if include_replacement and count >= 6:
            old = dict(all_rows[count - 1])
            old["id"] = "98"
            old["is_superseded"] = True
            old["homeScore"] = 1
            all_rows.append(old)
        games_path = root / "MEGA_games.csv"
        with games_path.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=game_fields)
            writer.writeheader()
            writer.writerows(all_rows)

        evidence_hashes = {}
        for game in all_rows:
            if game["is_superseded"]:
                continue
            game_id = str(game["id"])
            game_json = {
                "sourceUrl": f"https://neonsportz.com/leagues/MEGA/games/{game_id}",
                "game": {"pk": int(game_id), "homeScore": game["homeScore"], "awayScore": game["awayScore"],
                         "weekIndex": game["weekIndex"], "gameId": int(game["gameId"]), "stageIndex": 1,
                         "seasonIndex": 1, "status": 2, "home_fw": game["home_fw"], "away_fw": game["away_fw"],
                         "is_superseded": False},
                "sides": {},
            }
            for side, team, opponent, score, allowed in (("home", "Buccaneers", "Jets", game["homeScore"], game["awayScore"]),
                                                          ("away", "Jets", "Buccaneers", game["awayScore"], game["homeScore"])):
                own_yards = (game["weekIndex"] + 1) * 100 + (0 if side == "home" else 10)
                game_json["sides"][side] = {"team": team,
                    "teamStats": {"game": int(game_id), "weekIndex": game["weekIndex"], "offTotalYds": own_yards,
                                  "defTotalYds": 250 + game["weekIndex"], "tODiff": game["weekIndex"] - 2},
                    "categories": {name: [] for name in ("passing", "rushing", "receiving", "defense", "kicking", "punting")},
                    "players": {}}
            path = evidence / f"{game_id}.json"
            path.write_text(json.dumps(game_json), encoding="utf-8")
            evidence_hashes[f"games/{game_id}.json"] = sha(path)
        manifest = {"schemaVersion": 1, "csvSeasonIndex": 1, "calendarYear": 2027,
                    "snapshotId": "fixture-snapshot", "inputHashes": {
                        "MEGA_games.csv": sha(games_path), "MEGA_teams.csv": sha(teams_path),
                        "docs/data/import_metadata.json": sha(metadata_path)},
                    "evidenceHashes": evidence_hashes}
        (root / "data/performance_evidence/manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        self.addCleanup(temporary.cleanup)
        return root

    def test_six_game_windows_and_force_win_and_replacement(self):
        root = self.make_fixture(count=6, include_force_win=True, include_replacement=True)
        report = build_report(root)
        row = next(item for item in report["rows"] if item["team"] == "Buccaneers")
        self.assertEqual(row["gamesCount"], 6)
        self.assertEqual([game["id"] for game in row["current"]["games"]], ["103", "104", "105"])
        self.assertEqual([game["id"] for game in row["previous"]["games"]], ["100", "101", "102"])
        self.assertEqual(row["changes"]["yardsFor"]["value"], 300)
        self.assertEqual(row["changes"]["turnoverDiff"]["value"], 3)
        self.assertEqual(row["current"]["metricSamples"]["opponentWinPct"], 3)
        self.assertNotIn("98", [game["id"] for game in row["previous"]["games"]])
        tie_record = row["previous"]["games"][2]["opponentRecordBefore"]
        self.assertEqual(tie_record, {"wins": 0, "losses": 1, "ties": 1, "games": 2})

    def test_incomplete_sample_shows_current_stretch_and_null_change(self):
        root = self.make_fixture(count=4, include_force_win=False, include_replacement=False)
        report = build_report(root)
        row = next(item for item in report["rows"] if item["team"] == "Buccaneers")
        self.assertFalse(row["fullComparisonAvailable"])
        self.assertEqual(row["gamesUntilComparison"], 2)
        self.assertEqual([game["id"] for game in row["current"]["games"]], ["101", "102", "103"])
        self.assertIsNone(row["changes"]["pointsFor"]["value"])
        self.assertEqual(row["current"]["metricSamples"]["opponentWinPct"], 3)

    def test_force_win_does_not_change_pregame_record_and_first_game_sos_is_null(self):
        root = self.make_fixture(count=2, include_force_win=True, include_replacement=False)
        report = build_report(root)
        bucs = next(item for item in report["rows"] if item["team"] == "Buccaneers")
        jets = next(item for item in report["rows"] if item["team"] == "Jets")
        self.assertEqual(bucs["gamesCount"], 2)
        self.assertEqual(jets["gamesCount"], 2)
        self.assertIsNone(bucs["current"]["games"][0]["opponentWinPct"])
        self.assertEqual(bucs["current"]["games"][1]["opponentRecordBefore"],
                         {"wins": 0, "losses": 1, "ties": 0, "games": 1})

    def test_zero_schedule_denominator_has_null_value_and_reason(self):
        root = self.make_fixture(count=1, include_force_win=False, include_replacement=False)
        report = build_report(root)
        row = next(item for item in report["rows"] if item["team"] == "Buccaneers")
        self.assertIsNone(row["current"]["values"]["opponentWinPct"])
        self.assertEqual(row["current"]["metricSamples"]["opponentWinPct"], 0)
        self.assertTrue(row["current"]["reasons"]["opponentWinPct"])

    def test_html_and_json_are_repeatable_and_self_contained(self):
        root = self.make_fixture(count=6, include_force_win=False, include_replacement=False)
        report = build_report(root)
        with tempfile.TemporaryDirectory() as out:
            from mega.experiments.form.__main__ import write_report
            first, second = Path(out) / "first", Path(out) / "second"
            write_report(report, first)
            write_report(build_report(root), second)
            html = (first / "index.html").read_text(encoding="utf-8")
            saved = json.loads((first / "report.json").read_text(encoding="utf-8"))
            self.assertEqual(saved, report)
            self.assertEqual(html, (second / "index.html").read_text(encoding="utf-8"))
            self.assertEqual((first / "report.json").read_bytes(), (second / "report.json").read_bytes())
            self.assertIn('type="application/json"', html)
            self.assertNotIn("src=\"http", html)
            self.assertIn("последние три учтённые игры", html)
            self.assertIn("предыдущие три", html.lower())
            self.assertIn("последние матчи", html.lower())


if __name__ == "__main__":
    unittest.main()

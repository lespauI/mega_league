"""Fixture-based tests for the independent opponent scouting experiment."""

import csv
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from mega.experiments.scout.report import METRICS, _form, _schedule, _team_game, build_report
from mega.experiments.scout.render import write_report
from mega.inputs.cycle import canonical_input_sha256


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = list(rows[0])
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class ScoutExperimentTests(unittest.TestCase):
    def fixture(self, root: Path) -> None:
        (root / "docs/data").mkdir(parents=True)
        (root / "data/performance_evidence/games").mkdir(parents=True)
        games = [
            dict(id="1", gameId="101", homeTeam="Alpha", awayTeam="Beta", homeScore="24", awayScore="17",
                 seasonIndex="1", stageIndex="1", weekIndex="0", status="3", is_superseded="False",
                 home_fw="False", away_fw="False"),
            dict(id="2", gameId="102", homeTeam="Beta", awayTeam="Alpha", homeScore="20", awayScore="0",
                 seasonIndex="1", stageIndex="1", weekIndex="1", status="3", is_superseded="False",
                 home_fw="True", away_fw="False"),
            dict(id="3", gameId="104", homeTeam="Alpha", awayTeam="Beta", homeScore="14", awayScore="10",
                 seasonIndex="1", stageIndex="1", weekIndex="2", status="3", is_superseded="False",
                 home_fw="False", away_fw="False"),
            dict(id="4", gameId="103", homeTeam="Alpha", awayTeam="Beta", homeScore="0", awayScore="0",
                 seasonIndex="1", stageIndex="1", weekIndex="4", status="1", is_superseded="False",
                 home_fw="False", away_fw="False"),
        ]
        write_csv(root / "MEGA_games.csv", games)
        write_csv(root / "MEGA_teams.csv", [
            {"displayName": "Alpha", "abbrName": "A", "seasonIndex": "1", "calendarYear": "2027"},
            {"displayName": "Beta", "abbrName": "B", "seasonIndex": "1", "calendarYear": "2027"},
        ])
        write_csv(root / "MEGA_players.csv", [
            {"rosterId": "a-qb", "team": "Alpha", "fullName": "A Quarterback", "position": "QB",
             "isActive": "True", "isRetired": "False", "isFreeAgent": "False"},
            {"rosterId": "b-qb", "team": "Beta", "fullName": "B Quarterback", "position": "QB",
             "isActive": "True", "isRetired": "False", "isFreeAgent": "False"},
        ])
        write_csv(root / "mega_elo.csv", [{"Team": "Alpha", "Week 0+": "1500"},
                                             {"Team": "Beta", "Week 0+": "1500"}])

        def capture(game: dict, force_home: bool = False, passing_yards: int = 0) -> dict:
            sides = {}
            for side, team in (("home", game["homeTeam"]), ("away", game["awayTeam"])):
                player_id = "a-qb" if team == "Alpha" else "b-qb"
                row_id = str(int(game["id"]) * 100 + (1 if side == "home" else 2))
                row = {
                    "id": int(row_id), "statId": int(row_id) + 500, "playerId": player_id,
                    "playerName": "Quarterback", "position": "QB", "team": team,
                    "game": int(game["id"]), "seasonIndex": 1, "stageIndex": 1,
                    "weekIndex": int(game["weekIndex"]), "game_is_superseded": False,
                    "passYds": passing_yards if team == "Alpha" else 100,
                    "passTDs": 1, "passInts": 0, "passAtt": 20, "passComp": 15, "passSacks": 1,
                }
                team_stats = {
                    "game": int(game["id"]), "weekIndex": int(game["weekIndex"]),
                    "offPassYds": passing_yards if team == "Alpha" else 100,
                    "offRushYds": 60, "offTotalYds": passing_yards + 60 if team == "Alpha" else 160,
                    "defPassYds": 100, "defRushYds": 60, "defTotalYds": 160,
                    "tODiff": 1 if team == "Alpha" else -1,
                }
                sides[side] = {
                    "team": team, "teamStats": team_stats,
                    "categories": {"passing": [row_id], "rushing": [], "receiving": [],
                                   "defense": [], "kicking": [], "punting": []},
                    "players": {row_id: row},
                }
            return {
                "sourceUrl": f"https://neonsportz.com/leagues/MEGA/games/{game['id']}",
                "game": {
                    "pk": int(game["id"]), "gameId": int(game["gameId"]),
                    "homeScore": int(game["homeScore"]), "awayScore": int(game["awayScore"]),
                    "seasonIndex": 1, "stageIndex": 1, "weekIndex": int(game["weekIndex"]),
                    "status": int(game["status"]), "home_fw": force_home,
                    "away_fw": False, "is_superseded": False,
                },
                "sides": sides,
            }

        captures = {"1": capture(games[0], passing_yards=200),
                    "2": capture(games[1], force_home=True, passing_yards=999)}
        evidence_hashes = {}
        for game_id, data in captures.items():
            path = root / f"data/performance_evidence/games/{game_id}.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            evidence_hashes[f"games/{game_id}.json"] = digest(path)
        input_hashes = {name: digest(root / name) for name in ("MEGA_games.csv", "MEGA_teams.csv")}
        evidence_manifest = {
            "schemaVersion": 1,
            "csvSeasonIndex": 1,
            "calendarYear": 2027,
            "snapshotId": "fixture-snapshot",
            "inputHashes": input_hashes,
            "evidenceHashes": evidence_hashes,
        }
        (root / "data/performance_evidence/manifest.json").write_text(
            json.dumps(evidence_manifest), encoding="utf-8"
        )
        inputs = []
        for name in ("MEGA_games.csv", "MEGA_teams.csv", "MEGA_players.csv", "mega_elo.csv"):
            content = (root / name).read_bytes()
            inputs.append({"path": name, "sourceSha256": digest(root / name),
                           "canonicalSha256": canonical_input_sha256(content)})
        metadata = {
            "game": "Madden 27", "seasonIndex": 1, "seasonNumber": 2, "calendarYear": 2027,
            "completedThroughWeek": 2, "exportWeekIndex": 2, "nextScheduledWeek": 4,
            "eloSourceWeek": 0, "snapshotId": "fixture-snapshot", "hashContractVersion": 3,
            "hashNormalization": "newline-lf-v1", "inputs": inputs,
        }
        (root / "docs/data/import_metadata.json").write_text(json.dumps(metadata), encoding="utf-8")

    def test_build_uses_verified_game_protocols_and_excludes_force_wins_for_both_sides(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.fixture(root)
            report = build_report(root)
            self.assertEqual(report["feature"], "scout")
            self.assertEqual(report["schemaVersion"], 1)
            self.assertEqual(report["snapshotId"], "fixture-snapshot")
            self.assertEqual(report["coverage"]["completedProtocolGames"], 2)
            self.assertEqual(report["coverage"]["completedGames"], 3)
            self.assertEqual(report["coverage"]["eligibleGames"], 2)
            self.assertEqual(report["coverage"]["forceWinsExcluded"], 1)
            self.assertEqual(report["coverage"]["missingProtocolGames"], 1)
            self.assertEqual(report["protocolIssues"][0]["type"], "missing_protocol")
            by_team = {row["team"]: row for row in report["rows"]}
            self.assertEqual(by_team["Alpha"]["sampleSize"], 2)
            self.assertEqual(by_team["Beta"]["sampleSize"], 2)
            self.assertEqual(by_team["Alpha"]["record"], {"wins": 2, "losses": 0, "ties": 0})
            self.assertEqual(by_team["Beta"]["record"], {"wins": 0, "losses": 2, "ties": 0})
            self.assertEqual(by_team["Alpha"]["metrics"]["offPassYds"]["perGame"], 200)
            self.assertEqual(by_team["Alpha"]["metrics"]["offPassYds"]["sampleSize"], 1)
            self.assertEqual(by_team["Alpha"]["nextOpponent"], {"opponent": "Beta", "weekIndex": 4, "gameId": "4"})
            self.assertEqual(by_team["Alpha"]["keyPlayers"]["QB"]["name"], "A Quarterback")
            self.assertEqual(by_team["Alpha"]["keyPlayers"]["QB"]["total"], 200)
            self.assertIsNone(by_team["Alpha"]["keyPlayers"]["RB"])
            self.assertTrue(by_team["Alpha"]["keyPlayerReasons"]["RB"])
            self.assertIsNone(by_team["Alpha"]["form"]["changes"]["pointsFor"]["difference"])
            self.assertEqual(by_team["Alpha"]["form"]["gamesNeeded"], 4)
            self.assertEqual(report, build_report(root))

    def test_tied_game_is_a_tie_and_missing_box_score_metrics_stay_null(self):
        game = {"id": "1", "homeTeam": "Alpha", "awayTeam": "Beta", "homeScore": "17", "awayScore": "17",
                "weekIndex": "0"}
        capture = {"sides": {"home": {"teamStats": {}}, "away": {"teamStats": {}}}}
        result = _team_game(game, capture, "Alpha")
        self.assertEqual(result["outcome"], "T")
        self.assertIsNone(result["values"]["offTotalYds"])

    def test_form_requires_two_complete_three_game_windows(self):
        games = [
            {"id": str(index), "weekIndex": index, "values": {metric: (10 if index < 3 else 20) for metric in METRICS}}
            for index in range(6)
        ]
        partial = _form(games[:4])
        self.assertFalse(partial["comparisonReady"])
        self.assertEqual(partial["gamesNeeded"], 2)
        self.assertEqual(partial["recentSampleSize"], 3)
        self.assertEqual(partial["availableEarlierGames"], 1)
        self.assertIsNone(partial["changes"]["pointsFor"]["difference"])
        complete = _form(games)
        self.assertTrue(complete["comparisonReady"])
        self.assertEqual(complete["gamesNeeded"], 0)
        self.assertEqual(complete["changes"]["pointsFor"]["difference"], 10)

    def test_next_unplayed_match_accounts_for_a_bye_and_skips_superseded_rows(self):
        games = {
            "1": {"id": "1", "homeTeam": "A", "awayTeam": "B", "status": "3", "weekIndex": "4",
                  "seasonIndex": "1", "stageIndex": "1", "is_superseded": "False"},
            "2": {"id": "2", "homeTeam": "B", "awayTeam": "C", "status": "1", "weekIndex": "4",
                  "seasonIndex": "1", "stageIndex": "1", "is_superseded": "True"},
            "3": {"id": "3", "homeTeam": "A", "awayTeam": "C", "status": "1", "weekIndex": "5",
                  "seasonIndex": "1", "stageIndex": "1", "is_superseded": "False"},
        }
        result = _schedule(games, {"A", "B", "C"}, 4)
        self.assertEqual(result["A"], {"opponent": "C", "weekIndex": 5, "gameId": "3"})
        self.assertIsNone(result["B"])
        self.assertEqual(result["C"], {"opponent": "A", "weekIndex": 5, "gameId": "3"})

    def test_preview_copies_team_logos_and_keeps_all_assets_local(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.fixture(root)
            output = root / "preview"
            html_path, json_path = write_report(build_report(root), output)
            html = html_path.read_text(encoding="utf-8")
            logo_dir = output / "assets/teams"
            self.assertEqual(len(list(logo_dir.glob("*.png"))), 32)
            self.assertTrue((logo_dir / "az.png").is_file())
            self.assertIn('src="assets/teams/${TEAM_LOGOS[team]}.png"', html)
            self.assertNotRegex(html, r"(?:src|href)=[\"']https?://")
            self.assertEqual(json.loads(json_path.read_text(encoding="utf-8"))["snapshotId"], "fixture-snapshot")


if __name__ == "__main__":
    unittest.main()

"""Fixture-based tests for the standalone players experiment."""
from __future__ import annotations

import csv
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from mega.experiments.players.analytics import active_team_games, build_report


def write_csv(path: Path, fields: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def game(home: str, away: str, week: int, *, status: int = 2, force: bool = False,
         superseded: bool = False, season: int = 1, stage: int = 1) -> dict:
    return {
        "id": f"{home}-{away}-{week}-{status}", "gameId": f"src-{home}-{away}-{week}-{status}",
        "homeTeam": home, "awayTeam": away, "homeScore": "20", "awayScore": "17",
        "status": str(status), "weekIndex": str(week), "seasonIndex": str(season), "stageIndex": str(stage),
        "home_fw": str(force), "away_fw": "False", "is_superseded": str(superseded),
    }


def fixture_root(root: Path) -> None:
    root.mkdir(parents=True, exist_ok=True)
    game_fields = list(game("A", "B", 0))
    game_rows = [game("A", "B", 0), game("A", "C", 1), game("D", "E", 1, force=True),
                 game("A", "F", 1, superseded=True), game("A", "G", 3, status=1), game("A", "H", 3),
                 game("A", "P", 18), game("A", "Q", 2, season=0)]
    write_csv(root / "MEGA_games.csv", game_fields, game_rows)
    write_csv(root / "MEGA_teams.csv", ["displayName", "seasonIndex"], [{"displayName": x, "seasonIndex": "1"} for x in "ABCDEFGH"])

    roster_fields = ["id", "rosterId", "team", "fullName", "position", "playerBestOvr", "rookieYear", "yearsPro"]
    roster = [
        {"id": "obj-q", "rosterId": "q", "team": "A", "fullName": "Квотербек", "position": "QB", "playerBestOvr": "90", "rookieYear": "2022", "yearsPro": "5"},
        {"id": "obj-w1", "rosterId": "w1", "team": "B", "fullName": "Ресивер Один", "position": "WR", "playerBestOvr": "74", "rookieYear": "2027", "yearsPro": "0"},
        {"id": "obj-w2", "rosterId": "w2", "team": "A", "fullName": "Ресивер Два", "position": "WR", "playerBestOvr": "74", "rookieYear": "2027", "yearsPro": "0"},
        {"id": "obj-d1", "rosterId": "d1", "team": "A", "fullName": "Корнер Один", "position": "CB", "playerBestOvr": "73", "rookieYear": "2027", "yearsPro": "0"},
        {"id": "obj-d2", "rosterId": "d2", "team": "A", "fullName": "Корнер Два", "position": "CB", "playerBestOvr": "73", "rookieYear": "2027", "yearsPro": "0"},
    ]
    write_csv(root / "MEGA_players.csv", roster_fields, roster)

    write_csv(root / "MEGA_passing.csv",
              ["team__displayName", "player__rosterId", "player__fullName", "player__position", "gamesPlayed", "passTotalAtt", "passTotalComp", "passTotalYds", "passTotalTDs", "passTotalInts", "passTotalSacks"],
              [{"team__displayName": "A", "player__rosterId": "q", "player__fullName": "Квотербек", "player__position": "QB", "gamesPlayed": "2", "passTotalAtt": "60", "passTotalComp": "40", "passTotalYds": "800", "passTotalTDs": "8", "passTotalInts": "1", "passTotalSacks": "2"}])
    write_csv(root / "MEGA_rushing.csv",
              ["team__displayName", "player__rosterId", "player__fullName", "player__position", "gamesPlayed", "rushTotalAtt", "rushTotalYds", "rushTotalTDs", "rushTotalFum"],
              [{"team__displayName": "A", "player__rosterId": "q", "player__fullName": "Квотербек", "player__position": "QB", "gamesPlayed": "2", "rushTotalAtt": "4", "rushTotalYds": "20", "rushTotalTDs": "1", "rushTotalFum": "0"}])
    receiving_fields = ["team__displayName", "player__rosterId", "player__fullName", "player__position", "gamesPlayed", "recTotalCatches", "recTotalYds", "recTotalTDs", "recTotalDrops"]
    write_csv(root / "MEGA_receiving.csv", receiving_fields, [
        {"team__displayName": "A", "player__rosterId": "w1", "player__fullName": "Ресивер Один", "player__position": "WR", "gamesPlayed": "2", "recTotalCatches": "10", "recTotalYds": "100", "recTotalTDs": "1", "recTotalDrops": "0"},
        {"team__displayName": "B", "player__rosterId": "w1", "player__fullName": "Ресивер Один", "player__position": "WR", "gamesPlayed": "1", "recTotalCatches": "4", "recTotalYds": "40", "recTotalTDs": "0", "recTotalDrops": "0"},
        {"team__displayName": "A", "player__rosterId": "w2", "player__fullName": "Ресивер Два", "player__position": "WR", "gamesPlayed": "2", "recTotalCatches": "10", "recTotalYds": "90", "recTotalTDs": "1", "recTotalDrops": "0"},
    ])
    defense_fields = ["team__displayName", "player__rosterId", "player__fullName", "player__position", "gamesPlayed", "defTotalTackles", "defTotalSacks", "defTotalInts", "defTotalForcedFum", "defTotalFumRec", "defTotalTDs"]
    write_csv(root / "MEGA_defense.csv", defense_fields, [
        {"team__displayName": "A", "player__rosterId": player, "player__fullName": name, "player__position": "CB", "gamesPlayed": "2", "defTotalTackles": "10", "defTotalSacks": "2", "defTotalInts": "1", "defTotalForcedFum": "1", "defTotalFumRec": "0", "defTotalTDs": "0"}
        for player, name in (("d1", "Корнер Один"), ("d2", "Корнер Два"))
    ])
    write_csv(root / "mega_elo.csv", ["Team", "Week 0+"], [{"Team": "A", "Week 0+": "1500"}])

    inputs = []
    for filename in ["MEGA_teams.csv", "MEGA_games.csv", "MEGA_players.csv", "MEGA_passing.csv", "MEGA_rushing.csv", "MEGA_receiving.csv", "MEGA_defense.csv", "mega_elo.csv"]:
        raw = (root / filename).read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n")
        digest = hashlib.sha256(raw).hexdigest()
        inputs.append({"path": filename, "sourceSha256": digest, "workingSha256": digest, "canonicalSha256": digest})
    metadata = {
        "game": "Madden 27", "seasonIndex": 1, "seasonNumber": 2, "calendarYear": 2027,
        "completedThroughWeek": 4, "exportWeekIndex": 3, "nextScheduledWeek": 4, "eloSourceWeek": 0,
        "snapshotId": "fixture-players-01", "hashContractVersion": 3, "hashNormalization": "newline-lf-v1", "inputs": inputs,
    }
    (root / "docs/data").mkdir(parents=True, exist_ok=True)
    (root / "docs/data/import_metadata.json").write_text(json.dumps(metadata), encoding="utf-8")


class PlayersExperimentTests(unittest.TestCase):
    def test_active_team_games_filters_season_stage_status_replacements_and_force_wins(self):
        games = [game("A", "B", 0), game("C", "D", 0, force=True), game("E", "F", 0, superseded=True),
                 game("G", "H", 0, status=1), game("I", "J", 18), game("K", "L", 0, season=0),
                 game("M", "N", 0, stage=0)]
        counts, weeks = active_team_games(games, 1)
        self.assertEqual(counts, {"A": 1, "B": 1})
        self.assertEqual(weeks, {0: {"A": 1, "B": 1}})

    def test_fixture_handles_rookies_transfers_ties_partial_week_and_no_yard_double_count(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            fixture_root(root)
            report = build_report(root, weekly_points={"w1": 180, "q": 90})
            self.assertEqual(report["snapshotId"], "fixture-players-01")
            self.assertEqual(report["weekIndex"], 3)
            self.assertEqual(report["period"]["weekProgress"], {
                "weekIndex": 3, "scheduledGames": 2, "completedGames": 1, "isPartial": True,
            })
            self.assertEqual(report["summary"]["gamesExcludedAsForceWin"], 1)
            self.assertEqual(report["period"]["regularSeasonGames"], 3)

            receiver = next(row for row in report["rows"] if row["id"] == "w1")
            self.assertEqual(receiver["stats"]["recTotalYds"], 140)
            self.assertEqual(receiver["sampleGames"], 3)
            self.assertEqual(receiver["mvpIndex"], 60)
            self.assertEqual(report["races"]["mvp"][0]["id"], "w1")
            self.assertEqual(receiver["team"], "B")
            self.assertEqual(receiver["statsTeams"], ["A", "B"])
            self.assertTrue(receiver["rookie"])
            self.assertEqual(report["summary"]["multiTeamPlayers"], 1)
            self.assertEqual(len({row["id"] for row in report["rows"]}), len(report["rows"]))

            tied_droy = report["races"]["droy"][:2]
            self.assertEqual([row["rank"] for row in tied_droy], [1, 1])
            self.assertEqual({row["name"] for row in tied_droy}, {"Корнер Один", "Корнер Два"})
            self.assertEqual({row["id"] for row in report["races"]["oroy"][:2]}, {"w1", "w2"})

            attack_yards = next(row for row in report["teamDependence"] if row["team"] == "A" and row["metric"] == "offenseYards")
            receiving_yards = next(row for row in report["teamDependence"] if row["team"] == "A" and row["metric"] == "receivingYards")
            self.assertEqual(attack_yards["teamTotal"], 820)
            self.assertEqual(receiving_yards["teamTotal"], 190)
            self.assertNotEqual(attack_yards["teamTotal"], 1010)
            no_rush = next(row for row in report["teamDependence"] if row["team"] == "B" and row["metric"] == "rushAttempts")
            self.assertIsNone(no_rush["share"])
            self.assertIn("знаменателя", no_rush["reason"])

            self.assertEqual(build_report(root, weekly_points={"w1": 180, "q": 90}), report)


if __name__ == "__main__":
    unittest.main()

from __future__ import annotations

import unittest
from pathlib import Path
from types import SimpleNamespace

from mega.experiments.awards.html import render_html
from mega.experiments.awards.report import build_report, weekly_performances


def game(game_id: str, home: str, away: str, hs: int, aws: int, *, status: int = 3,
         week: int = 3, season: int = 1, stage: int = 1, home_fw: bool = False,
         away_fw: bool = False, superseded: bool = False) -> dict:
    return {
        "id": game_id,
        "gameId": f"legacy-{game_id}",
        "seasonIndex": str(season),
        "stageIndex": str(stage),
        "weekIndex": str(week),
        "status": str(status),
        "is_superseded": str(superseded),
        "home_fw": str(home_fw),
        "away_fw": str(away_fw),
        "homeTeam": home,
        "awayTeam": away,
        "homeScore": str(hs),
        "awayScore": str(aws),
    }


def stat(player_id: str, name: str, position: str, fantasy: float, *, side_team: str,
         offense: dict | None = None, defense: dict | None = None) -> dict:
    row = {
        "id": f"stat-{player_id}",
        "playerId": player_id,
        "playerName": name,
        "position": position,
        "team": side_team,
        "seasonIndex": 1,
        "stageIndex": 1,
        "weekIndex": 3,
        "game": "100",
        "game_is_superseded": False,
        "fantasy_points": str(fantasy),
    }
    row.update(offense or {})
    row.update(defense or {})
    return row


def evidence(game_row: dict, home_players: list[dict], away_players: list[dict]) -> dict:
    return {
        "game": {
            "pk": int(game_row["id"]),
            "seasonIndex": int(game_row["seasonIndex"]),
            "stageIndex": int(game_row["stageIndex"]),
            "weekIndex": int(game_row["weekIndex"]),
            "is_superseded": False,
        },
        "sides": {
            "home": {"team": game_row["homeTeam"], "players": {str(i): item for i, item in enumerate(home_players)}},
            "away": {"team": game_row["awayTeam"], "players": {str(i): item for i, item in enumerate(away_players)}},
        },
    }


def inputs(games: list[dict], evidence_by_game: dict[str, dict], *, players: dict | None = None,
           users: dict | None = None, elo: dict | None = None) -> dict:
    return {
        "context": SimpleNamespace(
            csv_season_index=1,
            export_stage_index=1,
            export_week_index=3,
            snapshot_id="fixture-snapshot",
            elo_source_week=0,
        ),
        "stageIndex": 1,
        "games": games,
        "evidence": evidence_by_game,
        "players": players or {},
        "users": users or {},
        "elo": elo or {},
        "eloColumn": "Week 0+",
    }


def row(report: dict, award_id: str) -> dict:
    return next(item for item in report["rows"] if item["id"] == award_id)


class NewspaperPerformanceTests(unittest.TestCase):
    def test_game_lines_and_tied_negative_minimum(self):
        g = game("100", "Bears", "Colts", 10, 7)
        stats = [
            stat("1", "Runner", "HB", 20, side_team="Bears", offense={"rushYds": 91, "recYds": 28}),
            stat("2", "Passer", "QB", -2, side_team="Bears", offense={"passComp": 0, "passInts": 1}),
            stat("3", "Receiver", "WR", -2, side_team="Bears", offense={"rushFum": 1}),
            stat("4", "Other", "QB", -1, side_team="Bears", offense={"passInts": 2}),
            stat("5", "Replaced", "QB", -8, side_team="Bears") | {"game_is_superseded": True},
        ]
        data = inputs([g], {"100": evidence(g, stats, [])})
        week = weekly_performances(data, build_report(data))[3]
        self.assertEqual([p["playerId"] for p in week["anti"]], ["2", "3"])
        self.assertEqual(week["lines"]["player:1@100"], {"rushYds": 91, "recYds": 28})
        self.assertEqual(week["lines"]["player:2@100"]["passComp"], 0)

    def test_no_negative_player_no_antihero(self):
        g = game("100", "Bears", "Colts", 10, 7)
        stats = [stat("1", "Neutral", "WR", 0, side_team="Bears")]
        data = inputs([g], {"100": evidence(g, stats, [])})
        self.assertEqual(weekly_performances(data, build_report(data))[3]["anti"], [])


class WeeklyAwardsTests(unittest.TestCase):
    def setUp(self) -> None:
        played = game("100", "Alpha", "Beta", 30, 20)
        scheduled = game("101", "Gamma", "Delta", 0, 0, status=1)
        force = game("102", "Epsilon", "Zeta", 14, 7, home_fw=True)
        alpha_players = [
            stat("rookie-qb", "Rookie QB", "QB", 50, side_team="Alpha",
                 offense={"passAtt": 20, "passYds": 240, "passTDs": 2, "passInts": 0, "passSacks": 0}),
            stat("edge", "Alpha Edge", "LE", 24, side_team="Alpha",
                 defense={"defSacks": "3.00", "defTotalTackles": 5}),
            stat("alpha-p", "Alpha P", "P", 0, side_team="Alpha", offense={"puntAtt": 2}),
        ]
        beta_players = [
            stat("vet-qb", "Veteran QB", "QB", 10, side_team="Beta",
                 offense={"passAtt": 18, "passYds": 160, "passTDs": 1, "passInts": 2, "passSacks": 2}),
            stat("vet-rb", "Veteran RB", "HB", 2, side_team="Beta",
                 offense={"rushAtt": 6, "rushYds": 20, "rushFum": 1}),
            stat("beta-p", "Beta P", "P", 0, side_team="Beta", offense={"puntAtt": 4}),
        ]
        self.inputs = inputs(
            [played, scheduled, force],
            {"100": evidence(played, alpha_players, beta_players)},
            players={"rookie-qb": {"yearsPro": "0"}, "vet-qb": {"yearsPro": "4"}},
            users={"Alpha": "Ада", "Beta": "Борис"},
            elo={"Alpha": 900.0, "Beta": 1100.0},
        )

    def test_builds_weekly_awards_from_boxscores_and_marks_partial_week(self) -> None:
        report = build_report(self.inputs)

        self.assertEqual(report["feature"], "awards")
        self.assertEqual(report["snapshotId"], "fixture-snapshot")
        self.assertEqual(report["seasonIndex"], 1)
        self.assertEqual(report["weekIndex"], 3)
        self.assertEqual(report["period"]["completedGames"], 1)
        self.assertEqual(report["period"]["scheduledGames"], 2)
        self.assertEqual(report["period"]["forceWinsExcluded"], 1)
        self.assertTrue(report["period"]["preliminary"])

        self.assertEqual(row(report, "mvp")["winners"][0]["name"], "Rookie QB")
        self.assertEqual(row(report, "offense")["winners"][0]["team"], "Alpha")
        self.assertEqual(row(report, "defense-player")["winners"][0]["name"], "Alpha Edge")
        self.assertEqual(row(report, "rookie")["winners"][0]["playerId"], "rookie-qb")
        self.assertEqual(row(report, "gm")["winners"][0]["name"], "Ада")
        self.assertEqual(row(report, "upset")["winners"][0]["team"], "Alpha")
        self.assertAlmostEqual(row(report, "upset")["statistic"]["value"], 75.97, places=1)
        self.assertAlmostEqual(report["expectationChart"][0]["home"]["deltaPct"], 75.97, places=1)
        self.assertAlmostEqual(report["expectationChart"][0]["away"]["deltaPct"], -75.97, places=1)
        self.assertIn("portraitStatus", row(report, "mvp")["winners"][0])
        self.assertEqual(row(report, "best-game")["statistic"]["value"], 10)
        self.assertEqual(row(report, "turnovers")["winners"][0]["team"], "Beta")
        self.assertEqual(row(report, "sacks")["winners"][0]["name"], "Alpha Edge")
        self.assertEqual(row(report, "sacks-allowed")["winners"][0]["team"], "Beta")
        self.assertEqual(row(report, "blowout")["winners"][0]["team"], "Alpha")
        self.assertEqual(row(report, "punts")["winners"][0]["team"], "Beta")

    def test_tied_game_awards_keep_every_winner(self) -> None:
        first = game("201", "Alpha", "Beta", 10, 10)
        second = game("202", "Gamma", "Delta", 3, 3)
        report = build_report(inputs([first, second], {}), week_index=3)

        tied_game = row(report, "best-game")
        self.assertEqual(tied_game["statistic"]["value"], 0)
        self.assertEqual(len(tied_game["winners"]), 2)
        self.assertEqual({winner["name"] for winner in tied_game["winners"]}, {"Alpha — Beta", "Gamma — Delta"})
        tied_defense = row(report, "defense-team")
        self.assertEqual({winner["team"] for winner in tied_defense["winners"]}, {"Gamma", "Delta"})

    def test_upset_is_unavailable_without_pregame_ratings(self) -> None:
        report = build_report(inputs(self.inputs["games"], self.inputs["evidence"], users=self.inputs["users"]))

        award = row(report, "upset")
        self.assertIsNone(award["statistic"]["value"])
        self.assertIn("стартовой ELO", award["unavailableReason"])

    def test_replaced_game_and_other_season_are_excluded(self) -> None:
        stale = game("old", "Alpha", "Beta", 49, 0, superseded=True)
        other_season = game("other-season", "Alpha", "Beta", 49, 0, season=0)
        active = game("new", "Alpha", "Beta", 21, 20)
        source = inputs([stale, other_season, active], {})
        report = build_report(source)

        self.assertEqual(report["period"]["completedGames"], 1)
        self.assertEqual(row(report, "best-game")["winners"][0]["game"]["id"], "new")
        self.assertEqual(row(report, "best-game")["statistic"]["value"], 1)

    def test_missing_protocol_keeps_score_awards_and_explains_player_data_gap(self) -> None:
        only_game = game("100", "Alpha", "Beta", 12, 0)
        report = build_report(inputs([only_game], {}))

        self.assertEqual(report["period"]["missingBoxscoreGames"], 1)
        self.assertEqual(row(report, "blowout")["winners"][0]["team"], "Alpha")
        self.assertIsNone(row(report, "mvp")["statistic"]["value"])
        self.assertTrue(any("личные игровые показатели могут быть неполными" in item for item in report["limitations"]))

    def test_html_provides_week_filters_copy_and_png_cards(self) -> None:
        html = render_html(build_report(self.inputs))

        self.assertIn('<html lang="ru">', html)
        self.assertIn('id="week"', html)
        self.assertIn('id="category"', html)
        self.assertIn("copyText", html)
        self.assertIn("drawCard", html)
        self.assertIn("expectationChart", html)
        self.assertIn("Выше и ниже ожиданий", html)
        self.assertIn("#faf6ec", html)
        self.assertIn('class="award-details"', html)
        self.assertIn("Скачать PNG", html)
        self.assertIn("Копировать итоги", html)

    def test_all_team_emblems_are_packaged_locally(self) -> None:
        teams = Path(__file__).resolve().parents[1] / "mega/experiments/assets/teams"
        files = list(teams.glob("*.png"))

        self.assertEqual(len(files), 32)
        self.assertTrue((teams / "az.png").is_file())


if __name__ == "__main__":
    unittest.main()

"""Fixture checks for the independent GM Efficiency experiment."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from mega.experiments.gm.__main__ import (
    accumulate_records,
    analyze_snapshot,
    fit_line,
    write_preview,
    _trend_result,
)
from mega.inputs.cycle import CycleContext


def game(game_id, home, away, *, season="1", stage="1", week="0", status="3",
         superseded="False", home_fw="False", away_fw="False", home_score="21", away_score="14"):
    return {
        "id": str(game_id), "homeTeam": home, "awayTeam": away,
        "seasonIndex": season, "stageIndex": stage, "weekIndex": week,
        "status": status, "is_superseded": superseded,
        "home_fw": home_fw, "away_fw": away_fw,
        "homeScore": home_score, "awayScore": away_score,
    }


class GMExperimentTests(unittest.TestCase):
    def test_record_scope_excludes_superseded_incomplete_force_win_and_later_week(self):
        teams = [{"displayName": "Alpha"}, {"displayName": "Beta"}]
        games = [
            game("regular", "Alpha", "Beta"),
            game("force", "Alpha", "Beta", week="1", home_fw="True"),
            game("superseded", "Alpha", "Beta", week="1", superseded="True"),
            game("incomplete", "Alpha", "Beta", week="1", status="1"),
            game("old-season", "Alpha", "Beta", season="0"),
            game("playoff", "Alpha", "Beta", stage="1", week="18"),
            game("later", "Alpha", "Beta", week="4"),
        ]
        records, counts = accumulate_records(teams, games, season_index=1, export_week_index=3)
        self.assertEqual(records["alpha"], {
            "wins": 1, "losses": 0, "ties": 0, "games": 1,
            "pointsFor": 21, "pointsAgainst": 14,
        })
        self.assertEqual(records["beta"]["losses"], 1)
        self.assertEqual(counts["eligibleGames"], 1)
        self.assertEqual(counts["completedGamesInScope"], 2)
        self.assertEqual(counts["forceWinGamesExcluded"], 1)
        self.assertEqual(counts["completedGamesBeyondExportWeek"], 1)

    def test_trend_uses_least_squares_and_clamps_display_expectation(self):
        line = fit_line([(0.0, 0.2), (1.0, 0.8)])
        self.assertAlmostEqual(line["slope"], 0.6)
        self.assertAlmostEqual(line["intercept"], 0.2)
        result = _trend_result({"slope": 0.0, "intercept": -0.3}, 50, 0.5, 4)
        self.assertEqual(result["rawExpectedWinPct"], -30.0)
        self.assertEqual(result["expectedWinPct"], 0.0)
        self.assertEqual(result["differencePp"], 50.0)
        self.assertEqual(result["winsEquivalent"], 2.0)
        self.assertTrue(result["boundaryClamped"])

    def test_report_contains_stable_rows_tiers_sources_and_sample_size(self):
        context = CycleContext("Madden 27", 1, 2, 2027, 1, 0, 1, 0, "fixture-snapshot", ())
        teams = [
            {"id": "1", "displayName": "Alpha", "abbrName": "ALP"},
            {"id": "2", "displayName": "Beta", "abbrName": "BET"},
            {"id": "3", "displayName": "Gamma", "abbrName": "GAM"},
            {"id": "4", "displayName": "Delta", "abbrName": "DEL"},
        ]
        games = [game("a", "Alpha", "Beta", home_score="21", away_score="14"),
                 game("b", "Gamma", "Delta", home_score="10", away_score="10")]
        elo = {"alpha": 1200.0, "beta": 1100.0, "gamma": 1000.0, "delta": 900.0}
        stats = []
        for name, yards in (("Alpha", 200), ("Beta", 150), ("Gamma", 100), ("Delta", 0)):
            stats.append({"team": name, "performance_games": "1",
                          "pass_att": "0" if name == "Delta" else "20",
                          "pass_yds": str(yards), "rush_att": "10", "rush_yds": "40"})
        roster = [{"team_name": name, "overall_score": str(score)} for name, score in
                  (("Alpha", 90), ("Beta", 80), ("Gamma", 70), ("Delta", 60))]
        report = analyze_snapshot(context=context, teams=teams, games=games, elo_map=elo,
                                  stats_rows=stats, roster_rows=roster,
                                  sources=[{"path": "fixture.csv", "sha256": "abc"}])
        self.assertEqual(report["feature"], "gm")
        self.assertEqual(report["schemaVersion"], 1)
        self.assertEqual(report["snapshotId"], "fixture-snapshot")
        self.assertEqual(report["weekIndex"], 0)
        self.assertEqual(report["sample"]["eligibleGames"], 2)
        self.assertEqual(len(report["rows"]), 4)
        self.assertEqual(report["sampleSensitivity"]["minTeamGames"], 1)
        self.assertEqual(report["sampleSensitivity"]["maxTeamGames"], 1)
        self.assertEqual(report["sampleSensitivity"]["oneWinLossSwingPpAtMinGames"], 100.0)
        alpha = next(row for row in report["rows"] if row["id"] == "team:1")
        self.assertEqual(alpha["sampleSize"]["games"], 1)
        self.assertEqual(alpha["record"]["winPct"], 1.0)
        self.assertEqual(alpha["efficiency"]["passing"]["value"], 10.0)
        self.assertEqual(alpha["efficiency"]["passing"]["denominator"], 20.0)
        self.assertTrue(alpha["tier"]["name"].startswith("Квартиль "))
        gamma = next(row for row in report["rows"] if row["team"] == "Gamma")
        self.assertEqual(gamma["record"]["ties"], 1)
        delta = next(row for row in report["rows"] if row["team"] == "Delta")
        self.assertIsNone(delta["efficiency"]["passing"]["value"])
        self.assertEqual(delta["efficiency"]["passing"]["nullReason"],
                         "Нет попыток паса или проверенной статистики паса")

        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / "preview"
            write_preview(report, out)
            saved = json.loads((out / "report.json").read_text(encoding="utf-8"))
            page = (out / "index.html").read_text(encoding="utf-8")
            self.assertEqual(saved, report)
            self.assertIn('id="report-data"', page)
            self.assertIn("team:1", page)
            self.assertNotIn("<script src=", page)
            first_page = page
            first_json = (out / "report.json").read_bytes()
            write_preview(report, out)
            self.assertEqual((out / "index.html").read_text(encoding="utf-8"), first_page)
            self.assertEqual((out / "report.json").read_bytes(), first_json)


if __name__ == "__main__":
    unittest.main()

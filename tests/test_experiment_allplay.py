import json
import tempfile
import unittest
from pathlib import Path

from mega.experiments.allplay.__main__ import (
    DEFAULT_CLOSE_MARGIN,
    build_rows,
    read_alternate_calendar,
    select_games,
    write_report,
)


def game(game_id, home, away, home_score, away_score, *, status="3", week=0,
         home_fw="False", away_fw="False"):
    return {
        "id": str(game_id), "weekIndex": week, "status": status,
        "homeTeam": home, "awayTeam": away,
        "homeScore": str(home_score), "awayScore": str(away_score),
        "home_fw": home_fw, "away_fw": away_fw,
    }


class AllPlayExperimentTests(unittest.TestCase):
    def row(self, rows, team, week=0):
        return next(row for row in rows if row["team"] == team and row["weekIndex"] == week)

    def test_allplay_counts_every_other_played_team_including_real_opponent(self):
        rows, weeks = build_rows(
            ["A", "B", "C", "D"],
            [game(1, "A", "B", 10, 0), game(2, "C", "D", 7, 7)],
        )

        self.assertEqual(self.row(rows, "A")["opponent"], "B")
        self.assertEqual((self.row(rows, "A")["allPlayW"], self.row(rows, "A")["allPlayL"], self.row(rows, "A")["allPlayT"]), (3, 0, 0))
        self.assertEqual((self.row(rows, "C")["allPlayW"], self.row(rows, "C")["allPlayL"], self.row(rows, "C")["allPlayT"]), (1, 1, 1))
        self.assertEqual(weeks[0]["allPlayWinsTotal"], weeks[0]["allPlayLossesTotal"])
        self.assertEqual(weeks[0]["allPlayTiesTotal"] % 2, 0)
        self.assertEqual(sum(row["allPlaySampleSize"] for row in rows), 12)

    def test_pending_game_and_bye_do_not_create_losses(self):
        rows, weeks = build_rows(
            ["A", "B", "C", "D", "E"],
            [game(1, "A", "B", 17, 10), game(2, "C", "D", 0, 0, status="1")],
        )

        self.assertEqual(weeks[0]["status"], "partial")
        self.assertEqual((self.row(rows, "A")["allPlayW"], self.row(rows, "A")["allPlayL"]), (1, 0))
        self.assertIsNone(self.row(rows, "C")["allPlayL"])
        self.assertIn("ещё не завершён", self.row(rows, "C")["nullReasons"]["teamScore"])
        self.assertIn("bye", self.row(rows, "E")["nullReasons"]["teamScore"])
        self.assertIsNone(self.row(rows, "E")["realL"])

    def test_zero_comparison_sample_stays_null_with_a_reason(self):
        rows, _ = build_rows(["A", "B"], [game(1, "A", "B", 0, 0, status="1")])

        for team in ("A", "B"):
            row = self.row(rows, team)
            self.assertEqual(row["allPlaySampleSize"], 0)
            self.assertIsNone(row["allPlayWinPct"])
            self.assertIn("завершённого матча", row["nullReasons"]["allPlay"])

    def test_force_win_and_close_game_are_exposed_as_independent_scenario_inputs(self):
        rows, _ = build_rows(
            ["A", "B", "C", "D"],
            [game(1, "A", "B", 21, 14), game(2, "C", "D", 28, 7, home_fw="True")],
        )

        close = self.row(rows, "A")
        force = self.row(rows, "C")
        self.assertEqual(DEFAULT_CLOSE_MARGIN, 7)
        self.assertTrue(close["closeEligible"])
        self.assertEqual((close["realW"], close["realL"]), (1, 0))
        self.assertTrue(force["forceWin"])
        self.assertEqual(force["realW"], 1)
        self.assertEqual(force["teamScore"], 28)
        self.assertEqual(close["allPlaySampleSize"], 1)
        self.assertEqual(close["allPlayL"], 0)
        self.assertEqual(close["allPlayW"], 1)
        for team in ("C", "D"):
            self.assertIsNone(self.row(rows, team)["allPlayWinPct"])
            self.assertEqual(self.row(rows, team)["allPlaySampleSize"], 0)

    def test_replaced_and_out_of_scope_games_are_filtered_before_comparison(self):
        current = game(2, "A", "B", 14, 7)
        current.update(seasonIndex="1", stageIndex="1", is_superseded="False")
        old = game(1, "A", "B", 0, 42)
        old.update(seasonIndex="1", stageIndex="1", is_superseded="True")
        postseason = game(3, "A", "B", 20, 10, week=18)
        postseason.update(seasonIndex="1", stageIndex="1", is_superseded="False")
        other_season = game(4, "A", "B", 0, 35)
        other_season.update(seasonIndex="0", stageIndex="1", is_superseded="False")
        preseason = game(5, "A", "B", 7, 0)
        preseason.update(seasonIndex="1", stageIndex="0", is_superseded="False")

        selected = select_games([old, postseason, other_season, preseason, current], 1)

        self.assertEqual([row["id"] for row in selected], ["2"])
        self.assertEqual(selected[0]["homeScore"], 14)

    def test_duplicate_team_appearance_is_reported_and_removed_symmetrically(self):
        rows, weeks = build_rows(
            ["A", "B", "C", "D"],
            [game(1, "A", "B", 21, 14), game(2, "A", "C", 10, 3), game(3, "C", "D", 7, 0)],
        )

        self.assertEqual(weeks[0]["ambiguousTeams"], ["A", "C"])
        self.assertIsNone(self.row(rows, "A")["teamScore"])
        self.assertIsNone(self.row(rows, "C")["allPlayWinPct"])
        self.assertEqual(weeks[0]["allPlayWinsTotal"], weeks[0]["allPlayLossesTotal"])

    def test_alternate_calendar_is_week_scoped_and_hashed(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "calendar.csv"
            path.write_text(
                "seasonIndex,weekIndex,homeTeam,awayTeam\n"
                "1,3,Bills,Jets\n"
                "0,3,A,B\n"
                "1,4,Giants,Eagles\n",
                encoding="utf-8",
            )
            calendar = read_alternate_calendar(path, 1)

        self.assertEqual(calendar["fileName"], "calendar.csv")
        self.assertEqual(calendar["games"], [{"weekIndex": 3, "homeTeam": "Bills", "awayTeam": "Jets"},
                                             {"weekIndex": 4, "homeTeam": "Giants", "awayTeam": "Eagles"}])
        self.assertEqual(len(calendar["sha256"]), 64)

    def test_report_writer_embeds_valid_json_in_standalone_html(self):
        sample = {
            "feature": "allplay", "schemaVersion": 1, "snapshotId": "test",
            "seasonIndex": 1, "weekIndex": 0, "sources": [], "limitations": [],
            "weeks": [], "rows": [], "alternateCalendar": None,
        }
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir)
            write_report(sample, output)
            embedded = (output / "index.html").read_text(encoding="utf-8").split(
                '<script id="report-data" type="application/json">', 1
            )[1].split("</script>", 1)[0]
            page = (output / "index.html").read_text(encoding="utf-8")
            teams_embedded = page.split(
                '<script id="teams-data" type="application/json">', 1
            )[1].split("</script>", 1)[0]
            self.assertEqual(json.loads(embedded), sample)
            self.assertEqual(len(json.loads(teams_embedded)), 32)
            self.assertIn('assets/teams/${info.code.toLowerCase()}.png', page)
            self.assertIn('id="exclude" type="checkbox" checked', page)
            self.assertNotIn("https://", page)
            self.assertEqual(len(list((output / "assets" / "teams").glob("*.png"))), 32)
            self.assertTrue((output / "assets" / "teams" / "az.png").is_file())
            self.assertEqual(json.loads((output / "report.json").read_text(encoding="utf-8")), sample)


if __name__ == "__main__":
    unittest.main()

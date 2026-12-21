import unittest

from mega.experiments.luck.__main__ import active_completed_games, build_rows


def game(game_id, home, away, home_score, away_score, **changes):
    row = {
        "id": str(game_id), "seasonIndex": "1", "stageIndex": "1", "weekIndex": "3",
        "status": "3", "is_superseded": "False", "home_fw": "False", "away_fw": "False",
        "homeTeam": home, "awayTeam": away, "homeScore": str(home_score), "awayScore": str(away_score),
    }
    row.update(changes)
    return row


def capture(home, away, home_to=0, away_to=0, home_yards=250, away_yards=240):
    return {
        "sides": {
            "home": {"team": home, "teamStats": {"tODiff": home_to, "offTotalYds": home_yards}},
            "away": {"team": away, "teamStats": {"tODiff": away_to, "offTotalYds": away_yards}},
        }
    }


class LuckExperimentTests(unittest.TestCase):
    def setUp(self):
        self.rankings = [
            {"team": "Alpha", "pythExpWinPct": "0.5"},
            {"team": "Bravo", "pythExpWinPct": "0.5"},
            {"team": "Charlie", "pythExpWinPct": "0.5"},
        ]
        self.games = [
            game("1", "Alpha", "Bravo", 20, 17),
            game("2", "Alpha", "Charlie", 10, 10),
            game("3", "Bravo", "Charlie", 10, 21),
            game("4", "Alpha", "Bravo", 28, 0, home_fw="True"),
            game("5", "Alpha", "Bravo", 1, 0, is_superseded="True"),
            game("6", "Alpha", "Bravo", 24, 21, status="1"),
            game("7", "Alpha", "Bravo", 7, 0, seasonIndex="0"),
            game("8", "Alpha", "Bravo", 7, 0, stageIndex="2"),
        ]
        self.captures = {
            "1": capture("Alpha", "Bravo", home_to=-1, away_to=1, home_yards=250, away_yards=240),
            "2": capture("Alpha", "Charlie", home_yards=300, away_yards=280),
            "3": capture("Bravo", "Charlie", home_yards=310, away_yards=270),
        }

    def test_luck_sign_ties_close_game_overlap_and_protocol_flags(self):
        rows, games = build_rows(self.rankings, self.games, self.captures, 1)
        by_team = {row["team"]: row for row in rows}
        alpha = by_team["Alpha"]
        bravo = by_team["Bravo"]

        self.assertEqual(alpha["record"], {"wins": 1, "losses": 0, "ties": 1})
        self.assertEqual(alpha["sampleSize"], 2)  # The Force Win in game 4 is excluded for both teams.
        self.assertEqual(alpha["actualWinEquivalents"], 1.5)
        self.assertEqual(alpha["expectedWinCount"], 1.0)
        self.assertEqual(alpha["luckIndex"], 0.5)
        self.assertEqual(alpha["closeGamesWithin3"], 2)
        self.assertEqual(alpha["closeGamesWithin8"], 2)
        self.assertEqual(alpha["winsWithNegativeTurnoverDiff"], 1)
        self.assertEqual(bravo["lossesWithYardageAdvantage"], 1)

        close = next(item for item in games if item["gameId"] == "2")
        self.assertTrue(close["closeWithin3"])
        self.assertTrue(close["closeWithin8"])
        self.assertEqual(len(games), 3)  # Force Win, superseded, scheduled and other-cycle games are absent.

    def test_completed_filter_keeps_current_games_before_force_win_exclusion(self):
        replacement = game("9", "Alpha", "Bravo", 17, 13)
        selected = active_completed_games(self.games + [replacement], 1)
        self.assertEqual({row["id"] for row in selected}, {"1", "2", "3", "4", "9"})
        self.assertNotIn("5", {row["id"] for row in selected})

    def test_zero_sample_has_null_index_with_reason(self):
        rows, games = build_rows(self.rankings, [], {}, 1)
        self.assertEqual(games, [])
        for row in rows:
            self.assertEqual(row["sampleSize"], 0)
            self.assertIsNone(row["luckIndex"])
            self.assertEqual(row["missingValueReasons"]["luckIndex"], "Нет завершённых учитываемых игр.")

    def test_existing_zero_pyth_value_remains_zero_for_a_scoreless_tie(self):
        rankings = [{"team": "Alpha", "pythExpWinPct": "0"}, {"team": "Bravo", "pythExpWinPct": "0"}]
        tied_game = game("0-0", "Alpha", "Bravo", 0, 0)
        rows, _ = build_rows(rankings, [tied_game], {"0-0": capture("Alpha", "Bravo")}, 1)
        alpha = next(row for row in rows if row["team"] == "Alpha")
        self.assertEqual(alpha["expectedWinCount"], 0)
        self.assertEqual(alpha["luckIndex"], 0.5)

    def test_repeat_is_deterministic(self):
        first = build_rows(self.rankings, self.games, self.captures, 1)
        second = build_rows(self.rankings, list(reversed(self.games)), self.captures, 1)
        self.assertEqual(first, second)


if __name__ == "__main__":
    unittest.main()

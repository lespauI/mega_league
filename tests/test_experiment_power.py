"""Fixture-based checks for the experimental team-power rating."""

import unittest

from mega.experiments.power.engine import events_from_evidence, score_period, power_period


def teams(*names):
    return {name: {"conference": "AFC" if index % 2 == 0 else "NFC"} for index, name in enumerate(names)}


def game(game_id, week, home, away, home_score, away_score, *, force_win=False, yards=100):
    return {
        "id": str(game_id),
        "weekIndex": week,
        "homeTeam": home,
        "awayTeam": away,
        "homeScore": home_score,
        "awayScore": away_score,
        "home_fw": force_win,
        "away_fw": False,
        "homeStats": {"offTotalYds": yards + home_score, "defTotalYds": yards + away_score},
        "awayStats": {"offTotalYds": yards + away_score, "defTotalYds": yards + home_score},
    }


class PowerRatingTests(unittest.TestCase):
    def test_new_rating_caps_games_and_neutralizes_vacant_elo(self):
        league = teams("A", "B", "C", "D")
        events = [game(1,0,"A","B",70,0), game(2,0,"C","D",28,0),
                  game(3,0,"D","A",40,0,force_win=True), game(4,1,"D","A",49,0)]
        ratings = {"A":1100,"B":900,"C":1100,"D":900}
        rows = {r["team"]:r for r in power_period(league,events,0,ratings,{"C"})}
        self.assertEqual(rows["A"]["score"],110)
        self.assertEqual(rows["C"]["score"],107.5)
        self.assertEqual(rows["B"]["score"],90)
        self.assertEqual(rows["A"]["pointDiffPerGame"],70)

    def test_only_forces_place_both_sides_last_until_they_play(self):
        league = teams("A", "B", "C", "D", "E")
        events = [game(1, 0, "A", "B", 21, 14), game(2, 0, "C", "D", 59, 7, force_win=True),
                  game(3, 1, "C", "A", 28, 0)]
        def period(week):
            return {r["team"]: r for r in power_period(league, events, week, dict.fromkeys(league, 1000), set())}
        rows = period(0)
        for team in ("C", "D"):
            self.assertEqual(rows[team]["rank"], 3)
            self.assertAlmostEqual(rows[team]["score"], rows["B"]["score"] - 0.01)
            self.assertEqual(rows[team]["games"], 0)
        self.assertIsNone(rows["E"]["rank"])
        self.assertEqual(period(1)["C"]["rank"], 1)
        self.assertEqual(period(1)["D"]["rank"], 4)

    def test_force_win_excludes_both_sides_and_tie_is_counted(self):
        league = teams("A", "B", "C")
        events = [
            game("tie", 0, "A", "B", 20, 20),
            game("force", 1, "A", "C", 80, 0, force_win=True),
        ]

        rows = {row["team"]: row for row in score_period(league, events, 1)}

        self.assertEqual((rows["A"]["games"], rows["A"]["wins"], rows["A"]["losses"], rows["A"]["ties"]), (1, 0, 0, 1))
        self.assertEqual(rows["A"]["winPct"], 0.5)
        self.assertEqual(rows["A"]["pointsFor"], 20)
        self.assertEqual(rows["A"]["excludedForceWinGames"], 1)
        self.assertEqual(rows["C"]["games"], 0)
        self.assertEqual(rows["C"]["excludedForceWinGames"], 1)
        self.assertIsNone(rows["C"]["rank"])
        self.assertIsNone(rows["C"]["score"])

    def test_zero_sample_has_null_rating_and_single_team_has_finite_rating(self):
        empty = score_period(teams("A", "B"), [], 0)
        self.assertTrue(all(row["score"] is None and row["rank"] is None for row in empty))

        one = score_period(teams("A", "B"), [game("one", 0, "A", "B", 10, 7)], 0)
        self.assertTrue(all(row["score"] is not None for row in one))
        self.assertTrue(all(row["componentZ"]["opponentQuality"] == 0 for row in one))
        self.assertTrue(all(row["opponentWinPct"] == 0.5 for row in one))

    def test_equal_ratings_share_a_rank(self):
        rows = score_period(teams("A", "B"), [game("tie", 0, "A", "B", 17, 17)], 0)
        self.assertEqual({row["rank"] for row in rows}, {1})
        self.assertEqual({row["score"] for row in rows}, {100})
        self.assertEqual({row["ties"] for row in rows}, {1})

    def test_weight_changes_can_change_the_order(self):
        league = teams("A", "B", "C", "D")
        points = game("points", 0, "A", "B", 40, 10)
        yards = game("yards", 0, "C", "D", 10, 20)
        points["homeStats"] = {"offTotalYds": 220, "defTotalYds": 180}
        points["awayStats"] = {"offTotalYds": 180, "defTotalYds": 220}
        yards["homeStats"] = {"offTotalYds": 500, "defTotalYds": 100}
        yards["awayStats"] = {"offTotalYds": 100, "defTotalYds": 500}
        events = [points, yards]

        point_rank = {row["team"]: row["rank"] for row in score_period(league, events, 0, {"pointDiff": 100})}
        efficiency_rank = {row["team"]: row["rank"] for row in score_period(league, events, 0, {"efficiency": 100})}

        self.assertEqual(point_rank["A"], 1)
        self.assertEqual(efficiency_rank["C"], 1)

    def test_future_results_do_not_change_an_earlier_week_rating(self):
        league = teams("A", "B", "C", "D")
        early = [game("ab", 0, "A", "B", 20, 10), game("cd", 0, "C", "D", 17, 7)]
        future = [game("ac", 1, "A", "C", 0, 70), game("bd", 1, "B", "D", 70, 0)]

        before = score_period(league, early, 0)
        after = score_period(league, early + future, 0)

        self.assertEqual(
            [(row["id"], row["rank"], row["score"], row["componentZ"]) for row in before],
            [(row["id"], row["rank"], row["score"], row["componentZ"]) for row in after],
        )

    def test_order_of_teams_and_games_does_not_change_results(self):
        league = teams("A", "B", "C", "D")
        events = [
            game("ab0", 0, "A", "B", 24, 21),
            game("cd0", 0, "C", "D", 14, 14),
            game("ac1", 1, "A", "C", 10, 30),
            game("bd1", 1, "B", "D", 35, 7),
        ]
        expected = score_period(league, events, 1)
        reordered = score_period(dict(reversed(list(league.items()))), list(reversed(events)), 1)

        self.assertEqual(
            [(row["id"], row["rank"], round(row["score"], 12)) for row in expected],
            [(row["id"], row["rank"], round(row["score"], 12)) for row in reordered],
        )

    def test_event_loader_uses_captured_ids_and_week_cutoff(self):
        game_rows = {
            "g1": {"id": "g1", "weekIndex": "0", "stageIndex": "1", "homeTeam": "A", "awayTeam": "B", "homeScore": "3", "awayScore": "0"},
            "g2": {"id": "g2", "weekIndex": "1", "stageIndex": "1", "homeTeam": "B", "awayTeam": "A", "homeScore": "99", "awayScore": "0"},
            "g3": {"id": "g3", "weekIndex": "0", "stageIndex": "1", "is_superseded": "True", "homeTeam": "A", "awayTeam": "B", "homeScore": "99", "awayScore": "0"},
            "g4": {"id": "g4", "weekIndex": "0", "stageIndex": "2", "homeTeam": "A", "awayTeam": "B", "homeScore": "99", "awayScore": "0"},
        }
        capture = {"sides": {
            "home": {"teamStats": {"offTotalYds": 120, "defTotalYds": 90}},
            "away": {"teamStats": {"offTotalYds": 90, "defTotalYds": 120}},
        }}

        events = events_from_evidence(game_rows, {"g1": capture, "g2": capture, "g3": capture, "g4": capture}, 0)

        self.assertEqual([event["id"] for event in events], ["g1"])

    def test_negative_weights_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "negative"):
            score_period(teams("A", "B"), [game("ab", 0, "A", "B", 10, 0)], 0, {"pointDiff": -1})


if __name__ == "__main__":
    unittest.main()

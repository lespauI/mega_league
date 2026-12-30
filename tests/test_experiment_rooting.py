import unittest
from types import SimpleNamespace

from mega.experiments import forecast_week

from mega.experiments.rooting.__main__ import build_report_data


class RootingReportTests(unittest.TestCase):
    def test_new_year_forecast_only_advances_on_the_approved_snapshot(self):
        cycle = SimpleNamespace(snapshot_id="98174b9f3f29e383", export_week_index=6, next_scheduled_week=7)
        self.assertEqual(forecast_week(cycle), 8)
        cycle.snapshot_id = "another-export"
        self.assertEqual(forecast_week(cycle), 7)

    def setUp(self):
        self.teams = {
            "A": {"conference": "AFC", "division": "AFC East", "currentRecord": "2-1-0"},
            "B": {"conference": "AFC", "division": "AFC East", "currentRecord": "1-2-0"},
        }
        self.game = [{"id": "g1", "weekIndex": 4, "home": "A", "away": "B"}]
        self.samples = [
            {"outcomes": "H", "playoff_teams": {"A", "B"}, "seeds": {"A": 1, "B": 7},
             "records": {"A": "10-7-0", "B": "9-8-0"}},
            {"outcomes": "A", "playoff_teams": {"B"}, "seeds": {"B": 4},
             "records": {"A": "9-8-0", "B": "10-7-0"}},
            {"outcomes": "T", "playoff_teams": {"A"}, "seeds": {"A": 5},
             "records": {"A": "9-7-1", "B": "9-8-0"}},
            {"outcomes": "H", "playoff_teams": {"A"}, "seeds": {"A": 2},
             "records": {"A": "11-6-0", "B": "8-9-0"}},
            {"outcomes": "A", "playoff_teams": set(), "seeds": {},
             "records": {"A": "8-9-0", "B": "10-7-0"}},
            {"outcomes": "T", "playoff_teams": {"B"}, "seeds": {"B": 6},
             "records": {"A": "9-7-1", "B": "9-7-1"}},
        ]

    def report(self, games=None, samples=None):
        return build_report_data(
            cycle={"snapshotId": "fixture", "seasonIndex": 1, "weekIndex": 4},
            team_info=self.teams,
            games=self.game if games is None else games,
            samples=self.samples if samples is None else samples,
            seed=0,
            min_reliable_samples=3,
        )

    def test_conditions_partition_sample_and_recover_baseline(self):
        report = self.report()
        team_a = next(row for row in report["teams"] if row["team"] == "A")
        self.assertEqual(team_a["playoffProbability"], 0.5)
        rows = {(row["team"], row["outcome"]): row for row in report["rows"] if row["gameId"] == "g1"}
        self.assertEqual(rows[("A", "H")]["sampleSize"], 2)
        self.assertEqual(rows[("A", "H")]["playoffProbability"], 1.0)
        game_outcome = report["games"][0]["outcomes"]["H"]["teams"]["A"]
        self.assertEqual(game_outcome["sampleSize"], 2)
        self.assertGreater(game_outcome["margin95"], 0)
        self.assertFalse(game_outcome["reliable"])
        self.assertEqual(rows[("A", "A")]["playoffProbability"], 0.0)
        self.assertEqual(rows[("A", "T")]["playoffProbability"], 0.5)
        self.assertEqual(report["validations"][0]["outcomeProbabilitiesSum"], 1.0)
        self.assertLess(report["validations"][0]["maxBaselineReconstructionError"], 1e-12)

    def test_absent_outcome_is_null_with_reason(self):
        samples = [sample for sample in self.samples if sample["outcomes"] != "T"]
        report = self.report(samples=samples)
        row = next(row for row in report["rows"] if row["team"] == "A" and row["outcome"] == "T")
        self.assertEqual(row["sampleSize"], 0)
        self.assertIsNone(row["playoffProbability"])
        self.assertEqual(row["nullReason"], "No simulations had this result")

    def test_multiple_game_outcomes_remain_aligned(self):
        games = [
            {"id": "g1", "weekIndex": 4, "home": "A", "away": "B"},
            {"id": "g2", "weekIndex": 4, "home": "B", "away": "A"},
        ]
        samples = [
            {**sample, "outcomes": pair}
            for sample, pair in zip(self.samples, ("HH", "HA", "AH", "TA", "AT", "TT"))
        ]
        report = self.report(games=games, samples=samples)
        self.assertEqual([sample["o"] for sample in report["observations"]], ["HH", "HA", "AH", "TA", "AT", "TT"])
        self.assertEqual([game["id"] for game in report["games"]], ["g1", "g2"])
        self.assertEqual(len(report["rows"]), 2 * 2 * 3)

    def test_seed_distribution_and_balance_scenarios_match_samples(self):
        report = self.report()
        team_a = next(row for row in report["teams"] if row["team"] == "A")
        self.assertEqual(sum(team_a["seedCounts"]), team_a["playoffCount"])
        self.assertEqual(sum(item["sampleSize"] for item in team_a["recordScenarios"]), 6)
        self.assertEqual(sum(item["playoffCount"] for item in team_a["recordScenarios"]), team_a["playoffCount"])

    def test_small_samples_are_marked_unreliable(self):
        report = self.report()
        tie_row = next(row for row in report["rows"] if row["team"] == "A" and row["outcome"] == "T")
        self.assertFalse(tie_row["reliable"])
        self.assertGreater(tie_row["margin95"], 0)


if __name__ == "__main__":
    unittest.main()

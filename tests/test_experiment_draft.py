"""Fixture-based checks for the isolated draft experiment."""
from __future__ import annotations

import unittest
from types import SimpleNamespace

from mega.experiments.draft.analytics import build_report


def context(completed: int = 4) -> SimpleNamespace:
    return SimpleNamespace(
        calendar_year=2027,
        csv_season_index=1,
        display_season=2,
        completed_through_week=completed,
        export_week_index=max(0, completed - 1),
        edition="Madden 27",
        snapshot_id="fixture-snapshot",
    )


def draft(name: str, round_no: int, pick_no: int, team: str, position: str, ovr: int, current_team: str | None = None) -> dict[str, str]:
    return {
        "Year": "2027", "Round": str(round_no), "Pick": str(pick_no), "Player": name,
        "Position": position, "Drafted Position": position, "Drafted Team": team,
        "Current Team": current_team or team, "Drafted OVR": str(ovr), "Current OVR": str(ovr),
        "Drafted Dev": "Normal", "Current Dev": "Normal",
    }


def player(player_id: str, name: str, round_no: str, pick_no: str, team: str, position: str, ovr: str, rookie_year: str = "2027") -> dict[str, str]:
    return {
        "id": player_id, "rosterId": f"roster-{player_id}", "fullName": name, "cleanName": name, "rookieYear": rookie_year,
        "draftRound": round_no, "draftPick": pick_no, "team": team, "position": position,
        "playerBestOvr": ovr, "playerSchemeOvr": ovr, "devTrait": "0",
    }


class DraftExperimentTests(unittest.TestCase):
    def setUp(self) -> None:
        self.drafts = [
            draft("Jorge Gomez", 1, 1, "A", "LG", 84),
            draft("Sam Davis", 2, 1, "A", "WR", 70, "B"),
            draft("Taylor Porter", 3, 1, "B", "CB", 70),
            draft("Mike Sheldon", 4, 1, "B", "TE", 68),
        ]
        self.players = [
            player("id-1", "Jorge Gomez", "1", "1", "A", "LG", "85"),
            player("id-2", "Sam Davis", "2", "1", "B", "WR", "75"),
            player("id-3", "Taylor Porter", "3", "1", "B", "CB", "74"),
            player("id-4", "Mike Sheldon", "4", "1", "B", "TE", "69"),
        ]

    def test_links_by_pick_and_id_and_keeps_drafted_team_separate(self) -> None:
        report = build_report(self.drafts, self.players, context())
        sam = next(row for row in report["rows"] if row["playerId"] == "id-2")
        self.assertEqual(sam["name"], "Sam Davis")
        self.assertEqual(sam["draftedTeam"], "A")
        self.assertEqual(sam["currentTeam"], "B")
        self.assertTrue(sam["movedTeams"])
        self.assertEqual(sam["ovrChange"], 5)
        self.assertEqual(report["summary"]["linkedPlayers"], 4)

    def test_undrafted_player_and_checkpoints_are_shown(self) -> None:
        players = self.players + [player("id-5", "Rookie Free Agent", "0", "0", "C", "HB", "66")]
        report = build_report(self.drafts, players, context(completed=4))
        self.assertEqual(report["summary"]["undraftedRookies"], 1)
        self.assertEqual(report["undrafted"][0]["playerId"], "id-5")
        self.assertEqual([item["week"] for item in report["checkpoints"] if item["status"] == "captured"], [4])
        self.assertEqual([item["week"] for item in report["checkpoints"] if item["status"] == "pending"], [8, 12, 18])

    def test_name_mismatch_does_not_attribute_results(self) -> None:
        players = [player("wrong-id", "Different Player", "1", "1", "A", "LG", "99")]
        report = build_report([self.drafts[0]], players, context())
        self.assertEqual(report["summary"]["linkedPlayers"], 0)
        self.assertIsNone(report["rows"][0]["playerId"])
        self.assertEqual(report["rows"][0]["linkStatus"], "name_mismatch")

    def test_duplicate_slot_is_not_arbitrarily_joined(self) -> None:
        duplicate = player("id-1b", "Jorge Gomez", "1", "1", "A", "LG", "90")
        report = build_report([self.drafts[0]], self.players[:1] + [duplicate], context())
        self.assertEqual(report["summary"]["linkedPlayers"], 0)
        self.assertEqual(report["rows"][0]["linkStatus"], "ambiguous_roster_slot")

    def test_duplicate_draft_slots_keep_distinct_stable_row_ids(self) -> None:
        second = dict(self.drafts[0], **{"Player": "Other Name"})
        report = build_report([self.drafts[0], second], self.players[:1], context())
        self.assertEqual(report["summary"]["unmatchedDraftPicks"], 2)
        self.assertEqual(len({row["rowId"] for row in report["rows"]}), 2)

    def test_class_mean_and_leave_one_out_comparison(self) -> None:
        report = build_report(self.drafts, self.players, context())
        self.assertEqual(report["summary"]["averageOvrChange"], 2.75)
        jorge = next(row for row in report["rows"] if row["playerId"] == "id-1")
        self.assertEqual(jorge["expectedChange"], 3.33)
        self.assertEqual(jorge["expectationBasis"], "class")
        self.assertEqual(jorge["sampleSize"], 3)
        self.assertAlmostEqual(jorge["changeVsExpected"], -2.33)
        self.assertEqual(report["teams"][0]["team"], "A")

    def test_empty_class_has_null_averages_and_no_division_error(self) -> None:
        report = build_report([], [], context())
        self.assertEqual(report["rows"], [])
        self.assertEqual(report["teams"], [])
        self.assertIsNone(report["summary"]["averageOvrChange"])
        self.assertEqual(report["summary"]["linkedPlayers"], 0)

    def test_redraft_order_is_deterministic_for_equal_ratings(self) -> None:
        self.players[0]["playerBestOvr"] = "75"
        self.players[1]["playerBestOvr"] = "75"
        report = build_report(self.drafts, self.players, context())
        self.assertEqual(report["redraftFirstRound"][0]["playerId"], "id-1")
        self.assertEqual(report["redraftFirstRound"][1]["playerId"], "id-2")

    def test_development_trait_progression_is_reported_by_player_and_position(self) -> None:
        self.players[1]["devTrait"] = "1"
        report = build_report(self.drafts, self.players, context())
        sam = next(row for row in report["rows"] if row["playerId"] == "id-2")
        self.assertEqual(sam["draftedDev"], "Normal")
        self.assertEqual(sam["currentDev"], "Star")
        self.assertEqual(sam["devChange"], 1)
        self.assertEqual(sam["devStatus"], "improved")
        self.assertEqual(report["summary"]["devImproved"], 1)
        self.assertEqual(next(row for row in report["developmentByPosition"] if row["position"] == "WR")["improved"], 1)

    def test_stat_impact_uses_roster_id_and_leave_one_out_position_mean(self) -> None:
        peer = player("peer", "WR Peer", "0", "0", "X", "WR", "75", "2025")
        receiving = [
            {"player__rosterId": "roster-id-2", "team__displayName": "Team A", "gamesPlayed": "3", "recTotalCatches": "6", "recTotalDrops": "1", "recTotalTDs": "0", "recTotalYds": "60"},
            {"player__rosterId": "roster-id-2", "team__displayName": "Team B", "gamesPlayed": "1", "recTotalCatches": "2", "recTotalDrops": "1", "recTotalTDs": "1", "recTotalYds": "40"},
            {"player__rosterId": "roster-peer", "team__displayName": "Team X", "gamesPlayed": "4", "recTotalCatches": "12", "recTotalDrops": "0", "recTotalTDs": "2", "recTotalYds": "160"},
        ]
        report = build_report(self.drafts, self.players + [peer], context(), stats_rows={"receiving": receiving})
        sam = next(row for row in report["rows"] if row["playerId"] == "id-2")
        yards = next(metric for metric in sam["impactMetrics"] if metric["metric"] == "rec_yards_per_game")
        self.assertEqual(yards["total"], 100)
        self.assertEqual(yards["denominator"], 4)
        self.assertEqual(yards["value"], 25)
        self.assertEqual(yards["positionAverage"], 40)
        self.assertEqual(yards["deltaFromPositionMean"], -15)
        self.assertEqual(yards["positionSampleSize"], 1)
        self.assertEqual(sam["impactNegative"], 6)
        wr_mean = next(row for row in report["positionMetrics"] if row["position"] == "WR" and row["metric"] == "rec_yards_per_game")
        self.assertEqual(wr_mean["average"], 32.5)
        self.assertEqual(wr_mean["sampleSize"], 2)

    def test_no_attempts_produces_null_metric_with_reason(self) -> None:
        qb_draft = draft("Jorge Gomez", 1, 1, "A", "QB", 65)
        qb_player = player("qb-id", "Jorge Gomez", "1", "1", "A", "QB", "65")
        report = build_report(
            [qb_draft],
            [qb_player],
            context(),
            stats_rows={"passing": [{"player__rosterId": "roster-qb-id", "team__displayName": "A", "gamesPlayed": "0", "passTotalAtt": "0", "passTotalComp": "0", "passTotalInts": "0", "passTotalSacks": "0", "passTotalTDs": "0", "passTotalYds": "0"}]},
        )
        metric = next(item for item in report["rows"][0]["impactMetrics"] if item["metric"] == "pass_yards_per_game")
        self.assertIsNone(metric["value"])
        self.assertEqual(metric["reason"], "no_attempts_or_games")


if __name__ == "__main__":
    unittest.main()

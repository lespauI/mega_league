"""Roster timeline contracts. All writes stay in temporary directories."""
from pathlib import Path
import tempfile
import unittest

from mega.roster.history import observation, read_history, write_history
from mega.roster.scoring import build_team_metrics


class RosterHistoryTests(unittest.TestCase):
    def test_partial_week_replaced_without_losing_preseason_or_previous_season(self):
        def point(season, week, source):
            return dict(season=season, week=week, source=source, teams={"A": {}})

        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "history.js"
            write_history(path, [point(1, 18, "final"), point(2, 0, "pre"),
                                 point(2, 4, "partial"), point(2, 4, "full")])
            points = read_history(path)
            self.assertEqual([p["source"] for p in points], ["final", "pre", "full"])
            raw = path.read_bytes()
            write_history(path, points + [points[-1]])
            self.assertEqual(raw, path.read_bytes())
            with self.assertRaisesRegex(ValueError, "Inconsistent"):
                write_history(path, points + [dict(points[-1], teams={})])
            self.assertEqual(raw, path.read_bytes())
            path.write_text(raw.decode().replace("Madden 27", "Madden 26"))
            with self.assertRaisesRegex(ValueError, "Incompatible"):
                read_history(path)

    def test_model_starters_and_partial_game_counts(self):
        clubs = {str(i): {"abbrev": str(i), "team_name": str(i)} for i in range(32)}
        squads = {code: [
            dict(team_abbrev=code, league="MEGA M27", position="QB", normalized_pos="QB",
                 ovr=ovr, player_name="Test", player_id=f"{code}_{ovr}", dev="2",
                 rosterId=f"r{code}_{ovr}", last_updated="2026-10-24 13:15")
            for ovr in (70, 90)] for code in clubs}
        metrics = build_team_metrics([p for squad in squads.values() for p in squad], clubs)
        meta = dict(game="Madden 27", seasonIndex=1, seasonNumber=2,
                    snapshotId="test", completedThroughWeek=5)
        game = dict(seasonIndex="1", weekIndex="4", stageIndex="1", status="2")
        games = [game, dict(game, status="1"), dict(game, seasonIndex="0"),
                 dict(game, is_superseded="True"), dict(game, stageIndex="0")]
        point = observation(meta, games, squads, metrics)
        self.assertEqual((point["played"], point["games"]), (1, 2))
        self.assertEqual(point["date"], "2026-10-24")
        for row in metrics:
            code = row["team_abbrev"]
            team = point["teams"][code]
            self.assertEqual(team["score"], row["overall_score"])
            self.assertEqual(team["rank"], row["overall_rank"])
            qb = team["units"]["off_pass"]["groups"]["QB"]
            self.assertEqual(qb["players"], {f"r{code}_90": ["Test", 90, "2", 96.3]})

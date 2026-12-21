"""Roster timeline contracts. All writes stay in temporary directories."""
from pathlib import Path
import tempfile
import unittest

from mega.roster.history import COLUMNS, observation, read_history, write_history
from mega.roster.scoring import build_team_metrics


class RosterHistoryTests(unittest.TestCase):
    def test_partial_week_replaced_without_losing_preseason_or_previous_season(self):
        def point(season, week, source):
            return dict(season=season, week=week, source=source,
                        teams={"A": {"units": {k: {"raw": 80} for k in COLUMNS}}})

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

    def test_same_roster_can_lose_ground_without_losing_absolute_strength(self):
        def point(week, values):
            teams = {c: {"units": {k: {"raw": n} for k in COLUMNS}} for c, n in values.items()}
            return {"season": 1, "week": week, "teams": teams}
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "history.js"
            write_history(path, [point(12, {"A": 70, "B": 80, "C": 90}),
                                 point(13, {"A": 85, "B": 80, "C": 90})])
            a, b = [p["teams"] for p in read_history(path)]
            self.assertEqual(a["B"]["absolute"], 50)
            self.assertEqual(b["B"]["absolute"], a["B"]["absolute"])
            self.assertEqual((a["B"]["absoluteRank"], b["B"]["absoluteRank"]), (2, 3))
            self.assertEqual(b["A"]["absolute"], 59.2)
            self.assertTrue(all(u["absolute"] == 59.2 for u in b["A"]["units"].values()))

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
            self.assertEqual(qb["players"], {f"r{code}_90": ["Test", 90, "2", 96.3, 1.0]})


class RosterModelTests(unittest.TestCase):
    @staticmethod
    def player(pos, ovr, **kw):
        return dict(position=pos, ovr=ovr, player_id=f"{pos}-{ovr}", **kw)

    def test_rush_ignores_fullback_and_both_units_weight_depth(self):
        from mega.roster.scoring import _score_unit_with_breakdown, score_unit

        group = [self.player("HB", v) for v in (60, 70, 90)]
        group += [self.player("WR", v) for v in (55, 60, 80, 90)]
        self.assertEqual(score_unit(group, "off_run"),
                         score_unit(group + [self.player("FB", 99)], "off_run"))
        for unit in ("off_pass", "off_run"):
            _, details = _score_unit_with_breakdown(group, unit)
            scores = {p["pos"]: p for p in details["positions"]}
            self.assertEqual(scores["RB"]["avg_unit_score"], 85)
            self.assertEqual([p["share"] for p in scores["RB"]["players"]], [.75, .25])
            if unit == "off_pass":
                self.assertEqual(scores["WR"]["avg_unit_score"], 80.5)
            else:
                self.assertAlmostEqual(scores["RB"]["contribution"], 33.06)

    def test_line_uses_each_position_once_and_excludes_practice_squad(self):
        from mega.roster.inputs import select_unit_starters

        line = [self.player(pos, 80) for pos in ("LT", "LG", "C", "RG", "RT")]
        line.extend([self.player("RG", 90), self.player("C", 95, isOnPracticeSquad="True")])
        for unit in ("off_run", "off_pass"):
            selected = select_unit_starters(line, unit)["OL"]
            self.assertEqual([p["player_id"] for p in selected], ["LT-80", "LG-80", "C-80", "RG-90", "RT-80"])

    def test_role_attributes_and_best_pass_rush_move(self):
        from mega.roster.scoring import _player_unit_score

        guard = self.player("LG", 70, passBlockRating=92, runBlockRating=62)
        self.assertEqual(_player_unit_score(guard, unit_type="off_pass"), 92)
        self.assertEqual(_player_unit_score(guard, unit_type="off_run"), 62)
        for pos in ("MIKE", "LEDGE", "DT"):
            player = self.player(pos, 70, finesseMovesRating=96, powerMovesRating=30,
                                 accelRating=80, blockShedRating=80, speedRating=80,
                                 strengthRating=80, zoneCoverRating=99, tackleRating=70)
            self.assertEqual(_player_unit_score(player, unit_type="pass_rush"), 84)
            player["zoneCoverRating"] = 20
            self.assertEqual(_player_unit_score(player, unit_type="pass_rush"), 84)
            if pos == "MIKE":
                self.assertEqual(_player_unit_score(player, unit_type="def_coverage"), 60)
            player["powerMovesRating"] = 100
            self.assertEqual(_player_unit_score(player, unit_type="pass_rush"), 85)

    def test_dev_ramp_and_custom_ladder(self):
        from mega.roster.scoring import _dev_multiplier

        for tier, cap in (("2", .07), ("3", .10)):
            for ovr in range(75, 86):
                self.assertAlmostEqual(_dev_multiplier(ovr, tier), cap * (ovr - 75) / 10)
            self.assertAlmostEqual(_dev_multiplier(99, tier), cap)
            self.assertEqual(_dev_multiplier(74, tier), 0)
        self.assertEqual(_dev_multiplier(85, "2", {"2": [(85, .12)]}), .12)

    def test_composite_and_pressure(self):
        from mega.roster.scoring import DEFAULT_OVERALL_UNIT_WEIGHTS, UNIT_POSITION_WEIGHTS, compute_overall_score

        self.assertEqual(DEFAULT_OVERALL_UNIT_WEIGHTS,
                         dict(off_pass=.30, off_run=.20, def_coverage=.25, pass_rush=.15, run_defense=.10))
        self.assertEqual(UNIT_POSITION_WEIGHTS["pass_rush"], dict(DE=.55, DT=.35, LB=.10))
        self.assertAlmostEqual(compute_overall_score({k: 100 if k == "run_defense" else 0 for k in COLUMNS}), 10)

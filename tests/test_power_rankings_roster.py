import hashlib
import unittest
import tempfile
from pathlib import Path

from scripts import power_rankings_roster as prr


class NormalizeUnitScoresTests(unittest.TestCase):
    def test_zscore_normalization_monotonic_and_bounded(self) -> None:
        raw = {"A": 10.0, "B": 20.0, "C": 30.0}

        normalized = prr.normalize_unit_scores(raw, method="zscore")

        self.assertGreater(normalized["C"], normalized["B"])
        self.assertGreater(normalized["B"], normalized["A"])

        for value in normalized.values():
            self.assertGreaterEqual(value, 0.0)
            self.assertLessEqual(value, 100.0)

    def test_equal_values_yield_neutral_scores(self) -> None:
        raw = {"A": 42.0, "B": 42.0}

        zscore = prr.normalize_unit_scores(raw, method="zscore")
        minmax = prr.normalize_unit_scores(raw, method="minmax")

        for mapping in (zscore, minmax):
            self.assertAlmostEqual(mapping["A"], 50.0)
            self.assertAlmostEqual(mapping["B"], 50.0)


class ComputeOverallScoreTests(unittest.TestCase):
    def test_default_weights_respected(self) -> None:
        units = {
            "off_pass": 100.0,
            "off_run": 0.0,
            "def_coverage": 0.0,
            "pass_rush": 0.0,
            "run_defense": 0.0,
        }

        score = prr.compute_overall_score(units)

        expected = 100.0 * prr.DEFAULT_OVERALL_UNIT_WEIGHTS["off_pass"]
        self.assertAlmostEqual(score, expected)

    def test_custom_weights_override_defaults(self) -> None:
        # Only pass in the units we want to participate in the
        # composite here so the expected value is easy to reason
        # about and not affected by defensive placeholders.
        units = {
            "off_pass": 50.0,
            "off_run": 100.0,
        }
        weights = {"off_pass": 0.10, "off_run": 0.90}

        score = prr.compute_overall_score(units, weights=weights)

        expected = (50.0 * 0.10 + 100.0 * 0.90) / (0.10 + 0.90)
        self.assertAlmostEqual(score, expected)


class BuildTeamMetricsRankingTests(unittest.TestCase):
    def _make_roster(
        self,
        team_abbrev: str,
        team_name: str,
        base_ovr: int,
        dev: str,
    ) -> list[dict]:
        players: list[dict] = []

        def add_player(position: str, index: int) -> None:
            players.append(
                {
                    "team_abbrev": team_abbrev,
                    "team_name": team_name,
                    "player_id": f"{team_abbrev}_{position}_{index}",
                    "player_name": f"{team_abbrev} {position}{index}",
                    "position": position,
                    "ovr": base_ovr,
                    "dev": dev,
                }
            )

        # Offense core: QB, RB, FB, 2x WR, 2x TE, 5x OL
        add_player("QB", 1)
        add_player("HB", 1)
        add_player("FB", 1)
        add_player("WR", 1)
        add_player("WR", 2)
        add_player("TE", 1)
        add_player("TE", 2)
        for index, position in enumerate(["LT", "RT", "LG", "RG", "C"], start=1):
            add_player(position, index)

        # Defense core: edge, interior DL, LBs, DBs
        add_player("LE", 1)
        add_player("RE", 1)
        add_player("DT", 1)
        add_player("DT", 2)
        add_player("MLB", 1)
        add_player("LOLB", 1)
        add_player("ROLB", 1)
        add_player("CB", 1)
        add_player("CB", 2)
        add_player("CB", 3)
        add_player("FS", 1)
        add_player("SS", 1)

        return players

    def _make_teams_index(self) -> dict:
        teams = [
            {"abbrev": "AAA", "team_name": "Alpha"},
            {"abbrev": "BBB", "team_name": "Beta"},
        ]
        return prr.build_team_index(teams)

    def test_higher_ovr_team_ranks_above_lower_ovr_team(self) -> None:
        teams_index = self._make_teams_index()

        players: list[dict] = []
        players.extend(self._make_roster("AAA", "Alpha", base_ovr=90, dev="0"))
        players.extend(self._make_roster("BBB", "Beta", base_ovr=70, dev="0"))

        metrics = prr.build_team_metrics(players, teams_index, normalization="zscore")
        by_abbrev = {row["team_abbrev"]: row for row in metrics}

        alpha = by_abbrev["AAA"]
        beta = by_abbrev["BBB"]

        self.assertGreater(alpha["overall_score"], beta["overall_score"])
        self.assertEqual(alpha["overall_rank"], 1)
        self.assertEqual(beta["overall_rank"], 2)

        for unit_rank_key in (
            "off_pass_rank",
            "off_run_rank",
            "def_cover_rank",
            "def_pass_rush_rank",
            "def_run_rank",
        ):
            self.assertLess(alpha[unit_rank_key], beta[unit_rank_key])

    def test_premium_dev_team_outranks_same_ovr_normal_dev_team(self) -> None:
        teams_index = self._make_teams_index()

        players: list[dict] = []
        players.extend(self._make_roster("AAA", "Alpha", base_ovr=90, dev="3"))
        players.extend(self._make_roster("BBB", "Beta", base_ovr=90, dev="0"))

        metrics = prr.build_team_metrics(players, teams_index, normalization="zscore")
        by_abbrev = {row["team_abbrev"]: row for row in metrics}

        alpha = by_abbrev["AAA"]
        beta = by_abbrev["BBB"]

        self.assertGreater(alpha["overall_score"], beta["overall_score"])
        self.assertEqual(alpha["overall_rank"], 1)
        self.assertEqual(beta["overall_rank"], 2)


class HtmlReportIncludesSorterTests(unittest.TestCase):
    def test_render_html_report_includes_sortable_table_script(self) -> None:
        # Build a minimal metrics payload with two teams so the HTML
        # generator has something to render.
        teams_metrics = [
            {
                "team_abbrev": "AAA",
                "team_name": "Alpha",
                "overall_score": 75.0,
                "overall_rank": 1,
                "off_pass_score": 80.0,
                "off_run_score": 70.0,
                "def_cover_score": 65.0,
                "def_pass_rush_score": 60.0,
                "def_run_score": 55.0,
                "dev_xf": 1,
                "dev_ss": 2,
                "dev_star": 3,
                "dev_normal": 4,
            },
            {
                "team_abbrev": "BBB",
                "team_name": "Beta",
                "overall_score": 50.0,
                "overall_rank": 2,
                "off_pass_score": 40.0,
                "off_run_score": 45.0,
                "def_cover_score": 55.0,
                "def_pass_rush_score": 50.0,
                "def_run_score": 60.0,
                "dev_xf": 0,
                "dev_ss": 1,
                "dev_star": 2,
                "dev_normal": 5,
            },
        ]

        with tempfile.TemporaryDirectory() as temp:
            out_path = Path(temp) / "test_power_rankings_roster_report.html"
            prr.render_html_report(str(out_path), teams_metrics, config={}, league_context={})

            html_bytes = out_path.read_bytes()
            html = html_bytes.decode("utf-8")

        self.assertIn("FB не входит в оценку", html)
        self.assertIn("Пасовая атака 25% + Выносная атака 20% + Каверидж 20% + "
                      "Пас-раш 20% + Защита против выноса 15%", html)
        self.assertIn("от 0% при 75 OVR до 10% при 85 OVR", html)
        # Lock the generated Russian report for this fixed fixture.
        self.assertEqual(
            hashlib.sha256(html_bytes).hexdigest(),
            "c338f7364eb78bceb9ebe2217fa7e91683c460a4d2dda7732439d412fb87b8c7",
        )

        # The roster power rankings page should include the simple
        # table sorter script so that clicking headers in the
        # .sortable table actually sorts rows.
        self.assertIn("Simple table sorter: click any <th> in a .sortable table to sort by that column", html)
        self.assertIn("function initSortableTables()", html)
        self.assertIn("table.sortable", html)


if __name__ == "__main__":  # pragma: no cover - manual test runner
    unittest.main()

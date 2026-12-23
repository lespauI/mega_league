import csv
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from mega.experiments.rivals.__main__ import build_report, render_html
from mega.inputs.cycle import canonical_input_sha256


def write_csv(path, rows, fields=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    if fields is None:
        fields = list(rows[0]) if rows else []
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def current_game(game_id, week, home, home_score, away, away_score, **extra):
    row = {
        "id": str(game_id), "gameId": str(game_id + 1000), "seasonIndex": "1",
        "stageIndex": "1", "weekIndex": str(week), "homeTeam": home,
        "homeScore": str(home_score), "awayTeam": away, "awayScore": str(away_score),
        "status": "3", "is_superseded": "False", "home_fw": "False",
        "away_fw": "False", "home_is_user": "True", "away_is_user": "True",
    }
    row.update(extra)
    return row


class RivalsExperimentTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.archive = self.root / "archive/madden-27/season-1-regular-season"
        self.archive.mkdir(parents=True)

        write_csv(self.root / "MEGA_teams.csv", [
            {"displayName": "A", "teamName": "A", "divName": "AFC East"},
            {"displayName": "B", "teamName": "B", "divName": "AFC East"},
        ])
        self.current_users = [
            {"Team": "A", "GM": "Альфа", "neonsportzUserName": "alpha", "sourceWeek": "0"},
            {"Team": "B", "GM": "Бета", "neonsportzUserName": "beta", "sourceWeek": "0"},
        ]
        write_csv(self.root / "MEGA_users.csv", self.current_users)
        current_rows = [
            current_game(101, 0, "A", 21, "B", 14, status="2"),
            current_game(102, 1, "B", 17, "A", 10, status="4"),
            current_game(103, 2, "A", 42, "B", 0, home_fw="True"),
            current_game(104, 3, "A", 0, "B", 35, is_superseded="True"),
            current_game(105, 3, "A", 35, "B", 0),
            current_game(106, 3, "A", 99, "B", 0, status="1"),
            current_game(107, 18, "A", 6, "B", 7),
            current_game(108, 19, "A", 50, "B", 0),
        ]
        write_csv(self.root / "MEGA_games.csv", current_rows)
        write_csv(self.root / "mega_elo.csv", [{"Team": "A", "Week 0+": "1500"}])
        inputs = []
        for name in ("MEGA_games.csv", "MEGA_users.csv", "MEGA_teams.csv", "mega_elo.csv"):
            raw = (self.root / name).read_bytes()
            digest = canonical_input_sha256(raw)
            inputs.append({"path": name, "sourceSha256": digest, "workingSha256": digest, "canonicalSha256": digest})
        metadata = {
            "game": "Madden 27", "seasonIndex": 1, "seasonNumber": 2, "calendarYear": 2027,
            "completedThroughWeek": 19, "exportWeekIndex": 18, "nextScheduledWeek": 19,
            "eloSourceWeek": 0, "snapshotId": "current-fixture", "hashContractVersion": 3,
            "hashNormalization": "newline-lf-v1", "inputs": inputs,
        }
        (self.root / "docs/data").mkdir(parents=True)
        (self.root / "docs/data/import_metadata.json").write_text(json.dumps(metadata), encoding="utf-8")

        self.archive_users = [
            {"Team": "A", "GM": "Альфа", "neonsportzUserName": "alpha", "sourceWeek": "15"},
            {"Team": "B", "GM": "Бета", "neonsportzUserName": "beta", "sourceWeek": "15"},
        ]
        write_csv(self.archive / "MEGA_users.csv", self.archive_users)
        archive_rows = [
            {"week": "1", "id": "201", "awayTeam": "B", "awayScore": "14", "homeTeam": "A", "homeScore": "17", "status": "3", "simmed": "False", "homeForceWin": "False", "awayForceWin": "False"},
            {"week": "3", "id": "202", "awayTeam": "A", "awayScore": "20", "homeTeam": "B", "homeScore": "20", "status": "3", "simmed": "False", "homeForceWin": "False", "awayForceWin": "False"},
            {"week": "4", "id": "203", "awayTeam": "B", "awayScore": "0", "homeTeam": "A", "homeScore": "99", "status": "3", "simmed": "False", "homeForceWin": "True", "awayForceWin": "False"},
            {"week": "16", "id": "204", "awayTeam": "B", "awayScore": "17", "homeTeam": "A", "homeScore": "24", "status": "3", "simmed": "False", "homeForceWin": "False", "awayForceWin": "False"},
        ]
        write_csv(self.archive / "games.csv", archive_rows)
        self._write_archive_manifest()

    def tearDown(self):
        self.temp.cleanup()

    def _write_archive_manifest(self):
        entries = []
        for name in ("games.csv", "MEGA_users.csv"):
            path = self.archive / name
            data = path.read_bytes()
            entries.append({"path": name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
        manifest = {"snapshotId": "archive-fixture", "capturedDate": "2026-11-11", "entries": entries}
        (self.archive / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        (self.archive / "import_metadata.json").write_text(
            json.dumps({"snapshotId": "archive-fixture", "seasonIndex": 0}), encoding="utf-8"
        )

    def test_build_report_filters_and_calculates_symmetric_head_to_head(self):
        report = build_report(self.root)
        pair = next(row for row in report["rows"] if row["type"] == "team_pair" and row["period"] == "all")
        self.assertEqual((pair["wins"], pair["losses"], pair["ties"]), (4, 2, 1))
        self.assertEqual(pair["pointDiff"], 44)
        self.assertEqual(pair["pointsFor"], 133)
        self.assertEqual(pair["pointsAgainst"], 89)
        self.assertEqual(pair["largestWin"]["margin"], 35)
        self.assertEqual(pair["closeGames"], 6)
        self.assertEqual(pair["division"]["sampleSize"], 6)
        self.assertEqual(pair["playoffs"]["sampleSize"], 1)
        self.assertEqual(pair["currentStreak"], {"result": "L", "count": 1})
        self.assertEqual(report["summary"]["includedGames"], 7)
        self.assertEqual(len([row for row in report["rows"] if row["type"] == "team_pair" and row["period"] == "all"]), 1)

    def test_current_history_includes_all_completed_statuses_only(self):
        report = build_report(self.root)
        pair = next(r for r in report["rows"] if r["type"] == "team_pair" and r["period"] == "season_2")
        self.assertEqual([(g["weekNumber"], g["scoreA"], g["scoreB"]) for g in pair["timeline"]],
                         [(1, 21, 14), (2, 10, 17), (4, 35, 0), (19, 6, 7)])

    def test_vacant_team_keeps_games_without_attributing_them_to_former_gm(self):
        self.current_users[0]["neonsportzUserName"] = ""
        users = self.root / "MEGA_users.csv"
        write_csv(users, self.current_users)
        path = self.root / "docs/data/import_metadata.json"
        metadata = json.loads(path.read_text())
        entry = next(item for item in metadata["inputs"] if item["path"] == users.name)
        for key in ("sourceSha256", "workingSha256", "canonicalSha256"):
            entry[key] = canonical_input_sha256(users.read_bytes())
        path.write_text(json.dumps(metadata))
        report = build_report(self.root)
        self.assertEqual(report["summary"]["includedGames"], 7)
        pair = next(row for row in report["rows"] if row["type"] == "gm_pair" and row["period"] == "all")
        self.assertEqual(pair["sampleSize"], 1)

    def test_gm_rows_only_use_the_confirmed_mapping_week(self):
        report = build_report(self.root)
        pair = next(row for row in report["rows"] if row["type"] == "gm_pair" and row["period"] == "all")
        self.assertEqual(pair["sampleSize"], 2)
        self.assertEqual((pair["wins"], pair["losses"], pair["ties"]), (2, 0, 0))
        self.assertEqual(pair["entityA"]["id"], "alpha")
        self.assertEqual(pair["teamMatchups"], ["Альфа (A) — Бета (B)"])

    def test_html_contains_keyboard_operable_filters_and_disclosure(self):
        html = render_html(build_report(self.root))
        self.assertIn('lang="ru"', html)
        self.assertIn('id="search" type="search"', html)
        self.assertIn('id="scope-filter"', html)
        self.assertIn('aria-pressed="true"', html)
        self.assertIn("Как читать баланс", html)
        self.assertIn("Пастельно-синий маркер означает преимущество A", html)

    def test_timeline_and_local_team_marks_are_embedded(self):
        report = build_report(self.root)
        pair = next(row for row in report["rows"] if row["type"] == "team_pair" and row["period"] == "all")
        self.assertEqual(len(pair["timeline"]), pair["sampleSize"])
        self.assertEqual(pair["timeline"][0]["scoreA"], 17)
        html = render_html(report)
        self.assertIn('data:image/png;base64,', html)
        self.assertIn('"code":"AZ"', html)
        self.assertIn('"slug":"az"', html)

    def test_historical_map_hash_is_checked_before_use(self):
        with (self.archive / "MEGA_users.csv").open("a", encoding="utf-8") as handle:
            handle.write("\n")
        with self.assertRaisesRegex(ValueError, "manifest"):
            build_report(self.root)


if __name__ == "__main__":
    unittest.main()

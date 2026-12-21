"""Fixture-based contract tests for the standalone DNA experiment."""

import csv
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from mega.experiments.dna.__main__ import build_report, derive_values


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_csv(path, rows, fields):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def side(team, game_id, week, marker, pass_att, rush_att, catches, ints, sacks):
    players = {}
    categories = {key: [] for key in ("passing", "rushing", "receiving", "defense", "kicking", "punting")}

    def add(dataset, player_id, position, fields):
        row_id = f"{game_id}-{team}-{dataset}-{marker}-{len(players)}"
        players[row_id] = {
            "game": int(game_id), "game_is_superseded": False, "id": int(hashlib.sha256(row_id.encode()).hexdigest()[:8], 16),
            "playerId": player_id, "statId": f"stat-{row_id}", "playerName": player_id,
            "position": position, "team": team, "seasonIndex": 1, "stageIndex": 1, "weekIndex": week,
            **fields,
        }
        categories[dataset].append(row_id)

    add("passing", f"{team}-qb", "QB", {"passAtt": pass_att, "passYds": pass_att * (5 + marker), "passInts": marker % 2})
    add("rushing", f"{team}-hb", "HB", {"rushAtt": rush_att, "rushYds": rush_att * (2 + marker)})
    add("receiving", f"{team}-wr", "WR", {"recCatches": catches, "recYds": catches * 10})
    add("receiving", f"{team}-te", "TE", {"recCatches": marker, "recYds": marker * 7})
    add("defense", f"{team}-def", "DE", {"defInts": ints, "defSacks": sacks})
    return {
        "team": team,
        "teamStats": {"game": int(game_id), "weekIndex": week},
        "categories": categories,
        "players": players,
    }


def make_capture(game_id, home, away, week, home_score, away_score, home_fw=False, away_fw=False, superseded=False, marker=1):
    return {
        "sourceUrl": f"https://neonsportz.com/leagues/MEGA/games/{game_id}",
        "game": {
            "pk": int(game_id), "homeScore": home_score, "awayScore": away_score, "weekIndex": week,
            "gameId": int(game_id) + 10_000, "stageIndex": 1, "seasonIndex": 1, "status": 2,
            "home_fw": home_fw, "away_fw": away_fw, "is_superseded": superseded,
        },
        "sides": {
            "home": side(home, game_id, week, marker, 20 + marker, 12 + marker, 5 + marker, marker % 2, marker),
            "away": side(away, game_id, week, marker + 1, 25 + marker, 10 + marker, 7 + marker, marker + 1, marker + 1),
        },
    }


class DNAExperimentTests(unittest.TestCase):
    def fixture_root(self, root):
        games = [
            {"id": "100", "gameId": "10100", "homeTeam": "Alpha", "awayTeam": "Bravo", "homeScore": "17", "awayScore": "17", "status": "2", "weekIndex": "0", "seasonIndex": "1", "stageIndex": "1", "home_fw": "False", "away_fw": "False", "is_superseded": "False"},
            {"id": "200", "gameId": "10200", "homeTeam": "Gamma", "awayTeam": "Delta", "homeScore": "20", "awayScore": "10", "status": "2", "weekIndex": "0", "seasonIndex": "1", "stageIndex": "1", "home_fw": "True", "away_fw": "False", "is_superseded": "False"},
            {"id": "300", "gameId": "10300", "homeTeam": "Alpha", "awayTeam": "Delta", "homeScore": "3", "awayScore": "30", "status": "2", "weekIndex": "0", "seasonIndex": "1", "stageIndex": "1", "home_fw": "False", "away_fw": "False", "is_superseded": "True"},
            {"id": "300", "gameId": "10300", "homeTeam": "Alpha", "awayTeam": "Gamma", "homeScore": "24", "awayScore": "21", "status": "2", "weekIndex": "0", "seasonIndex": "1", "stageIndex": "1", "home_fw": "False", "away_fw": "False", "is_superseded": "False"},
            {"id": "400", "gameId": "10400", "homeTeam": "Bravo", "awayTeam": "Delta", "homeScore": "0", "awayScore": "0", "status": "1", "weekIndex": "1", "seasonIndex": "1", "stageIndex": "1", "home_fw": "False", "away_fw": "False", "is_superseded": "False"},
        ]
        game_fields = list(games[0])
        write_csv(root / "MEGA_games.csv", games, game_fields)
        teams = [
            {"displayName": name, "abbrName": name[:3].upper(), "conferenceName": "Test", "divisionName": "Fixture", "seasonIndex": "1"}
            for name in ("Alpha", "Bravo", "Gamma", "Delta")
        ]
        write_csv(root / "MEGA_teams.csv", teams, list(teams[0]))
        (root / "docs/data").mkdir(parents=True)
        meta = {"game": "Madden 27", "seasonIndex": 1, "seasonNumber": 2, "calendarYear": 2027, "exportStageIndex": 1, "exportWeekIndex": 1, "snapshotId": "fixture-snapshot", "inputs": []}
        for path in ("MEGA_games.csv", "MEGA_teams.csv"):
            meta["inputs"].append({"path": path, "workingSha256": digest(root / path)})
        (root / "docs/data/import_metadata.json").write_text(json.dumps(meta), encoding="utf-8")

        evidence = root / "data/performance_evidence"
        (evidence / "games").mkdir(parents=True)
        captures = {
            "100": make_capture("100", "Alpha", "Bravo", 0, 17, 17, marker=1),
            "200": make_capture("200", "Gamma", "Delta", 0, 20, 10, home_fw=True, marker=2),
            "300": make_capture("300", "Alpha", "Gamma", 0, 24, 21, marker=3),
        }
        evidence_hashes = {}
        for game_id, capture in captures.items():
            path = evidence / "games" / f"{game_id}.json"
            path.write_text(json.dumps(capture), encoding="utf-8")
            evidence_hashes[f"games/{game_id}.json"] = digest(path)
        manifest = {
            "schemaVersion": 1, "csvSeasonIndex": 1, "calendarYear": 2027, "snapshotId": "fixture-snapshot",
            "inputHashes": {
                "MEGA_games.csv": digest(root / "MEGA_games.csv"),
                "MEGA_teams.csv": digest(root / "MEGA_teams.csv"),
                "docs/data/import_metadata.json": digest(root / "docs/data/import_metadata.json"),
            },
            "evidenceHashes": evidence_hashes,
        }
        (evidence / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

    def test_metrics_keep_zero_denominators_null_with_reason(self):
        raw, values, reasons = derive_values({
            "games": 1, "forceWinsExcluded": 0, "passAttempts": 0, "passYards": 0, "passInts": 0,
            "rushAttempts": 0, "rushYards": 0, "defensiveInts": 0, "sacks": 0,
            "receptions": 0, "positionReceptions": {"WR": 0, "TE": 0, "RB/FB": 0, "Прочие": 0},
            "receiverReceptions": {}, "missingFields": set(),
        })
        self.assertEqual(raw["games"], 1)
        self.assertIsNone(values["passShare"])
        self.assertEqual(reasons["passShare"], "Нет пасовых и выносных попыток.")
        self.assertIsNone(values["receptionHHI"])
        self.assertEqual(reasons["receptionHHI"], "Нет приёмов за включённые игры.")

    def test_current_fixture_filters_force_win_replacement_and_partial_week(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.fixture_root(root)
            out = root / ".cache/preview/dna"
            report = build_report(root, out)
            by_team = {row["team"]: row for row in report["rows"]}
            self.assertEqual(report["weekIndex"], 1)
            self.assertTrue(report["period"]["isPartialWeek"])
            self.assertEqual(report["period"]["completedCurrentWeekGames"], 0)
            self.assertEqual(by_team["Alpha"]["sampleSize"], 2)
            self.assertEqual(by_team["Bravo"]["sampleSize"], 1)
            self.assertEqual(by_team["Gamma"]["sampleSize"], 1)
            self.assertEqual(by_team["Delta"]["sampleSize"], 0)
            self.assertEqual(by_team["Gamma"]["raw"]["forceWinsExcluded"], 1)
            self.assertEqual(by_team["Delta"]["raw"]["forceWinsExcluded"], 1)
            self.assertIsNone(by_team["Delta"]["values"]["passShare"])
            self.assertIn("Нет пасовых", by_team["Delta"]["missingReasons"]["passShare"])
            self.assertNotIn("ALP", [neighbor["id"] for neighbor in by_team["Alpha"]["neighbors"]])
            self.assertEqual({neighbor["team"] for neighbor in by_team["Alpha"]["neighbors"]}, {"Bravo", "Gamma"})
            first_json = (out / "report.json").read_bytes()
            first_html = (out / "index.html").read_bytes()
            build_report(root, out)
            self.assertEqual((out / "report.json").read_bytes(), first_json)
            self.assertEqual((out / "index.html").read_bytes(), first_html)


if __name__ == "__main__":
    unittest.main()

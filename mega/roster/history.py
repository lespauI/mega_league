"""One observation per played week, using the roster report's own scoring model."""
from __future__ import annotations

import json
from pathlib import Path

from mega.inputs.games import is_active_regular_season_game
from .inputs import read_csv
from .scoring import (
    DEFAULT_OVERALL_UNIT_WEIGHTS, _compute_ranks, _score_unit_with_breakdown,
    compute_overall_score, normalize_unit_scores,
)

COLUMNS = {
    "off_pass": "off_pass_score",
    "off_run": "off_run_score",
    "def_coverage": "def_cover_score",
    "pass_rush": "def_pass_rush_score",
    "run_defense": "def_run_score",
}
MODEL_VERSION = 2
HISTORY = Path("docs/data/roster_history.js")
PREFIX = "window.rosterHistory="


def observation(metadata, games, players, metrics):
    if metadata["game"] != "Madden 27":
        raise ValueError("Roster history is scoped to Madden 27")
    week = metadata["completedThroughWeek"]
    schedule = [g for g in games if is_active_regular_season_game(g, metadata["seasonIndex"])
                and int(g["weekIndex"]) + 1 == week]
    played = sum(g["status"] in {"2", "3", "4"} for g in schedule)
    if week and not played:
        raise ValueError("Missing games for roster observation")
    if len(metrics) != 32 or len(players) != 32:
        raise ValueError("Expected 32 Madden 27 rosters")
    teams = {}
    for row in metrics:
        code = row["team_abbrev"]
        squad = players[code]
        by_id = {p["player_id"]: p for p in squad}
        if not squad or len(by_id) != len(squad) or any(p["league"] != "MEGA M27" for p in squad):
            raise ValueError(f"Invalid Madden 27 roster for {code}")
        units = {}
        for unit, column in COLUMNS.items():
            raw, details = _score_unit_with_breakdown(squad, unit)
            groups = {}
            for group in details["positions"]:
                starters = {}
                for entry in group["players"]:
                    p = by_id[entry["player_id"]]
                    starters[p["rosterId"]] = [p["player_name"], p["ovr"], p["dev"], entry["unit_score"], entry["share"]]
                groups[group["pos"]] = {"value": group["contribution"], "players": starters}
            units[unit] = {"score": row[column], "raw": raw, "groups": groups}
        teams[code] = {"score": row["overall_score"], "rank": row["overall_rank"], "units": units}
    return {
        "season": metadata["seasonNumber"], "week": week, "played": played, "games": len(schedule),
        "date": max(p["last_updated"][:10] for squad in players.values() for p in squad),
        "source": metadata["snapshotId"], "teams": teams,
    }


def read_history(path):
    history = json.loads(path.read_text().removeprefix(PREFIX).removesuffix(";\n"))
    if (history.get("modelVersion") != MODEL_VERSION or history["weights"] != DEFAULT_OVERALL_UNIT_WEIGHTS
            or history["edition"] != "Madden 27"):
        raise ValueError("Incompatible roster history")
    return history["points"]


def _add_absolute_scores(points):
    """Apply the first observation's unit distributions to every roster."""
    baseline = points[0]["teams"]
    reference = {key: {c: team["units"][key]["raw"] for c, team in baseline.items()} for key in COLUMNS}
    for point in points:
        teams = point["teams"]
        fixed = {}
        for key in COLUMNS:
            current = {c: team["units"][key]["raw"] for c, team in teams.items()}
            fixed[key] = normalize_unit_scores(current, reference=reference[key])
        scores = {c: compute_overall_score({k: fixed[k][c] for k in COLUMNS}) for c in teams}
        ranks = _compute_ranks(scores)
        for code, row in teams.items():
            row["absolute"] = round(scores[code], 1)
            row["absoluteRank"] = ranks[code]
            for key in COLUMNS:
                row["units"][key]["absolute"] = round(fixed[key][code], 1)


def write_history(path, points):
    # A partial week is superseded by its latest export, including the final result.
    by_week = {(p["season"], p["week"]): p for p in points}
    ordered = [by_week[key] for key in sorted(by_week)]
    if not ordered or any(p["teams"].keys() != ordered[-1]["teams"].keys() for p in ordered):
        raise ValueError("Inconsistent roster history")
    _add_absolute_scores(ordered)
    data = {"edition": "Madden 27", "modelVersion": MODEL_VERSION,
            "weights": DEFAULT_OVERALL_UNIT_WEIGHTS, "points": ordered}
    payload = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    path.write_text(PREFIX + payload + ";\n")


def update_history(root, players, metrics):
    previous = root / ".cache/roster_history.js"
    points = read_history(previous if previous.exists() else root / HISTORY)
    metadata = json.loads((root / "docs/data/import_metadata.json").read_text())
    current = observation(metadata, read_csv(root / "MEGA_games.csv"), players, metrics)
    key = current["season"], current["week"]
    if (points[-1]["season"], points[-1]["week"]) > key:
        raise ValueError("Active snapshot predates roster history")
    write_history(root / HISTORY, points + [current])

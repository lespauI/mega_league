"""Inputs and calculations for the experimental game-power report.

The score combines four league-standardized signals. It is an exploratory
ordering aid and does not change the existing ELO, standings, roster ratings,
or playoff calculations.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
from pathlib import Path
from typing import Any, Iterable, Mapping

from mega.inputs.cycle import CycleContext
from mega.inputs.evidence_bundle import evidence_source
from mega.inputs.games import flag
from mega.inputs.csv import load_csv
from mega.stats.performance import load_evidence


DEFAULT_WEIGHTS = {
    "opponentQuality": 20,
    "pointDiff": 35,
    "efficiency": 25,
    "form": 20,
}
COMPONENT_LABELS = {
    "opponentQuality": "Качество соперников",
    "pointDiff": "Разница очков",
    "efficiency": "Разница ярдов",
    "form": "Последние 3 игры",
}


def _finite(value: Any, label: str) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{label} must be numeric, got {value!r}") from exc
    if not math.isfinite(number):
        raise ValueError(f"{label} must be finite, got {value!r}")
    return number


def _bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    return flag(value)


def _team_id(name: str) -> str:
    return "team:" + name.strip().casefold()


def _standardize(values: Mapping[str, float | None]) -> dict[str, float | None]:
    available = [value for value in values.values() if value is not None]
    if not available:
        return {key: None for key in values}
    mean = sum(available) / len(available)
    variance = sum((value - mean) ** 2 for value in available) / len(available)
    deviation = math.sqrt(variance)
    return {
        key: (None if value is None else (value - mean) / deviation if deviation else 0.0)
        for key, value in values.items()
    }


def events_from_evidence(
    games: Mapping[str, Mapping[str, Any]],
    captures: Mapping[str, Mapping[str, Any]],
    through_week: int,
) -> list[dict[str, Any]]:
    """Make a canonical event list from validated exports and game captures."""
    events = []
    for game_id, game in games.items():
        if game_id not in captures or int(game["weekIndex"]) > through_week:
            continue
        if _bool(game.get("is_superseded", False)):
            continue
        if "stageIndex" in game and str(game["stageIndex"]) != "1":
            continue
        capture = captures[game_id]
        events.append(
            {
                "id": str(game_id),
                "weekIndex": int(game["weekIndex"]),
                "homeTeam": str(game["homeTeam"]),
                "awayTeam": str(game["awayTeam"]),
                "homeScore": _finite(game["homeScore"], "homeScore"),
                "awayScore": _finite(game["awayScore"], "awayScore"),
                "home_fw": _bool(game.get("home_fw", False)),
                "away_fw": _bool(game.get("away_fw", False)),
                "homeStats": dict(capture["sides"]["home"]["teamStats"]),
                "awayStats": dict(capture["sides"]["away"]["teamStats"]),
            }
        )
    events.sort(key=lambda event: (event["weekIndex"], event["id"]))
    return events


def _is_force_win(event: Mapping[str, Any]) -> bool:
    return _bool(event.get("home_fw", False)) or _bool(event.get("away_fw", False))


def _prior_opponent_win_pct(
    opponent: str, game_week: int, events: Iterable[Mapping[str, Any]]
) -> tuple[float, int]:
    wins = ties = losses = 0
    for event in events:
        if event["weekIndex"] >= game_week or _is_force_win(event):
            continue
        if event["homeTeam"] == opponent:
            scored, allowed = event["homeScore"], event["awayScore"]
        elif event["awayTeam"] == opponent:
            scored, allowed = event["awayScore"], event["homeScore"]
        else:
            continue
        if scored > allowed:
            wins += 1
        elif scored < allowed:
            losses += 1
        else:
            ties += 1
    count = wins + ties + losses
    # Week zero has no prior opponent results. Use the neutral league baseline.
    return ((wins + 0.5 * ties) / count if count else 0.5), count


def _weight_total(weights: Mapping[str, float]) -> float:
    values = [_finite(weights.get(key, 0), f"weight {key}") for key in DEFAULT_WEIGHTS]
    if any(value < 0 for value in values):
        raise ValueError("Weights cannot be negative")
    return sum(values)


def score_period(
    teams: Mapping[str, Mapping[str, Any]],
    events: Iterable[Mapping[str, Any]],
    through_week: int,
    weights: Mapping[str, float] | None = None,
) -> list[dict[str, Any]]:
    """Rate all teams using only non-Force-Win games through ``through_week``.

    The opponent result for a game is based on that opponent's record strictly
    before the game week. This avoids same-week and future-result leakage.
    """
    supplied_weights = dict(DEFAULT_WEIGHTS if weights is None else weights)
    weights = {key: supplied_weights.get(key, 0) for key in DEFAULT_WEIGHTS}
    total_weight = _weight_total(weights)
    events = sorted(
        (event for event in events if int(event["weekIndex"]) <= through_week),
        key=lambda event: (int(event["weekIndex"]), str(event["id"])),
    )
    played: dict[str, list[dict[str, Any]]] = {name: [] for name in teams}
    excluded: dict[str, int] = {name: 0 for name in teams}
    for event in events:
        home, away = str(event["homeTeam"]), str(event["awayTeam"])
        if home not in teams or away not in teams:
            raise ValueError(f"Game {event['id']} references an unknown team")
        if _is_force_win(event):
            excluded[home] += 1
            excluded[away] += 1
            continue
        for name, opponent, side, other in (
            (home, away, "home", "away"), (away, home, "away", "home")
        ):
            scored = _finite(event[f"{side}Score"], f"{side}Score")
            allowed = _finite(event[f"{other}Score"], f"{other}Score")
            stats = event.get(f"{side}Stats") or {}
            offense = _finite(stats.get("offTotalYds", 0), "offTotalYds")
            defense = _finite(stats.get("defTotalYds", 0), "defTotalYds")
            opponent_pct, opponent_games = _prior_opponent_win_pct(opponent, int(event["weekIndex"]), events)
            played[name].append(
                {
                    "id": str(event["id"]),
                    "weekIndex": int(event["weekIndex"]),
                    "pointDiff": scored - allowed,
                    "yardageDiff": offense - defense,
                    "opponentQuality": opponent_pct,
                    "opponentGames": opponent_games,
                }
            )

    raw: dict[str, dict[str, float | None]] = {}
    for name in teams:
        records = played[name]
        if records:
            recent = records[-3:]
            raw[name] = {
                "opponentQuality": sum(row["opponentQuality"] for row in records) / len(records),
                "pointDiff": sum(row["pointDiff"] for row in records) / len(records),
                "efficiency": sum(row["yardageDiff"] for row in records) / len(records),
                "form": sum(row["pointDiff"] for row in recent) / len(recent),
            }
        else:
            raw[name] = {key: None for key in DEFAULT_WEIGHTS}

    standardized = {
        key: _standardize({name: values[key] for name, values in raw.items()})
        for key in DEFAULT_WEIGHTS
    }
    rows = []
    for name, team in teams.items():
        records = played[name]
        component_z = {key: standardized[key][name] for key in DEFAULT_WEIGHTS}
        if not records:
            weighted = None
            score = None
        else:
            weighted = (
                sum((weights[key] / total_weight) * (component_z[key] or 0.0) for key in DEFAULT_WEIGHTS)
                if total_weight
                else 0.0
            )
            score = 100 + weighted * 10
        rows.append(
            {
                "id": _team_id(name),
                "team": name,
                "conference": team.get("conference") or None,
                "games": len(records),
                "excludedForceWinGames": excluded[name],
                "opponentPriorGames": sum(row["opponentGames"] for row in records),
                "wins": sum(row["pointDiff"] > 0 for row in records),
                "losses": sum(row["pointDiff"] < 0 for row in records),
                "ties": sum(row["pointDiff"] == 0 for row in records),
                "winPct": (
                    (sum(row["pointDiff"] > 0 for row in records) + 0.5 * sum(row["pointDiff"] == 0 for row in records)) / len(records)
                    if records
                    else None
                ),
                "pointsFor": sum(
                    _finite(event["homeScore"] if event["homeTeam"] == name else event["awayScore"], "score")
                    for event in events
                    if not _is_force_win(event) and name in (event["homeTeam"], event["awayTeam"])
                ),
                "pointsAgainst": sum(
                    _finite(event["awayScore"] if event["homeTeam"] == name else event["homeScore"], "score")
                    for event in events
                    if not _is_force_win(event) and name in (event["homeTeam"], event["awayTeam"])
                ),
                "pointDiffPerGame": raw[name]["pointDiff"],
                "yardageDiffPerGame": raw[name]["efficiency"],
                "opponentWinPct": raw[name]["opponentQuality"],
                "formPointDiffPerGame": raw[name]["form"],
                "formGames": min(3, len(records)),
                "componentZ": component_z,
                "score": score,
                "weightedScore": weighted,
                "rank": None,
            }
        )
    ranked = sorted((row for row in rows if row["score"] is not None), key=lambda row: (-row["score"], row["team"].casefold()))
    previous_score: float | None = None
    previous_rank = 0
    for index, row in enumerate(ranked, 1):
        if previous_score is None or not math.isclose(row["score"], previous_score, abs_tol=1e-10):
            previous_rank = index
            previous_score = row["score"]
        row["rank"] = previous_rank
    return sorted(rows, key=lambda row: (row["rank"] is None, row["rank"] or 10**6, row["team"].casefold()))


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_verified_snapshot(root: Path) -> tuple[CycleContext, dict[str, Any]]:
    root = Path(root).resolve()
    context = CycleContext.from_file(root / "docs/data/import_metadata.json", root)
    metadata = json.loads((root / "docs/data/import_metadata.json").read_text(encoding="utf-8"))
    source = evidence_source(root)
    manifest, games, teams, captures, _player_rows, _categories = load_evidence(
        root, source, context.csv_season_index
    )
    if manifest.get("snapshotId") != context.snapshot_id:
        raise ValueError("Performance evidence snapshot does not match import metadata")
    team_rows = load_csv(root / "MEGA_teams.csv")
    team_meta = {
        row["displayName"]: {
            "conference": row.get("conferenceName", ""),
        }
        for row in team_rows
        if row.get("seasonIndex") == str(context.csv_season_index) and row.get("displayName")
    }
    if not team_meta:
        raise ValueError("No teams were found for the active season")
    if set(team_meta) != set(teams):
        raise ValueError("Verified team inventory differs from the current season export")
    events = events_from_evidence(games, captures, context.export_week_index)
    if not events:
        raise ValueError("No completed game evidence is available through the exported week")

    elo_path = root / "mega_elo.csv"
    elo_column = f"Week {context.elo_source_week}+"
    elo_ratings: dict[str, float] = {}
    with elo_path.open(newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        if elo_column not in (reader.fieldnames or []):
            raise ValueError(f"ELO source column is missing: {elo_column}")
        for row in reader:
            team = (row.get("Team") or "").strip()
            if team:
                elo_ratings[team] = _finite(row.get(elo_column), f"ELO {team}")
    if set(elo_ratings) != set(team_meta):
        raise ValueError("ELO and current team inventories do not match")
    elo_order = sorted(elo_ratings, key=lambda name: (-elo_ratings[name], name.casefold()))
    elo_ranks = {name: index for index, name in enumerate(elo_order, 1)}

    schedule_count_by_week: dict[int, int] = {}
    for game in games.values():
        week = int(game["weekIndex"])
        if week <= context.export_week_index:
            schedule_count_by_week[week] = schedule_count_by_week.get(week, 0) + 1
    source_manifest_path = source / "manifest.json"
    capture_ids = sorted(event["id"] for event in events)
    source_files = [
        {
            "path": "docs/data/import_metadata.json",
            "sha256": _sha256(root / "docs/data/import_metadata.json"),
        },
        {
            "path": "MEGA_games.csv",
            "sha256": next(item["canonicalSha256"] for item in metadata["inputs"] if item["path"] == "MEGA_games.csv"),
        },
        {
            "path": "MEGA_teams.csv",
            "sha256": next(item["canonicalSha256"] for item in metadata["inputs"] if item["path"] == "MEGA_teams.csv"),
        },
        {"path": "mega_elo.csv", "sha256": _sha256(elo_path)},
        {"path": "data/performance_evidence/manifest.json", "sha256": _sha256(source_manifest_path)},
    ]
    source_files.extend(
        {
            "path": f"data/performance_evidence/games/{game_id}.json",
            "sha256": manifest["evidenceHashes"][f"games/{game_id}.json"],
        }
        for game_id in capture_ids
    )
    return context, {
        "teams": team_meta,
        "events": events,
        "eloRatings": elo_ratings,
        "eloRanks": elo_ranks,
        "sourceFiles": source_files,
        "scheduleCountByWeek": schedule_count_by_week,
        "capturedCountByWeek": {
            week: sum(event["weekIndex"] == week for event in events)
            for week in sorted({event["weekIndex"] for event in events})
        },
    }


POWER_WEIGHTS = {"margin": 75, "elo": 25}
POWER_LABELS = {"margin": "Разница очков с лимитом ±28", "elo": "Стартовый ELO"}


def power_period(teams, events, week, ratings, vacant):
    # Keep the original score_period as the historical backtest benchmark.
    rows = score_period(teams, events, week)
    margins = {name: [] for name in teams}
    for event in events:
        if event["weekIndex"] <= week and not _is_force_win(event):
            gap = max(-28, min(28, event["homeScore"] - event["awayScore"]))
            margins[event["homeTeam"]].append(gap)
            margins[event["awayTeam"]].append(-gap)
    diff = _standardize({t:sum(v)/len(v) if v else None for t,v in margins.items()})
    elo = _standardize(ratings)
    for row in rows:
        t = row["team"]
        row["componentZ"] = {"margin":diff[t], "elo":0 if t in vacant else elo[t]}
        if diff[t] is not None:
            row["weightedScore"] = sum(row["componentZ"][k]*w/100 for k,w in POWER_WEIGHTS.items())
            row["score"] = 100 + 10*row["weightedScore"]
    # Only forced results: share a provisional last place until the first played game.
    lowest = min((r["score"] for r in rows if r["games"]), default=None)
    if lowest is not None:
        for row in rows:
            if not row["games"] and row["excludedForceWinGames"]:
                row["score"] = lowest - 0.01
                row["weightedScore"] = (row["score"] - 100) / 10
    rows.sort(key=lambda r: (r["score"] is None, -(r["score"] or 0), r["team"]))
    for i,r in enumerate(rows):
        if r["score"] is not None:
            r["rank"] = rows[i-1]["rank"] if i and abs(r["score"]-rows[i-1]["score"])<1e-10 else i+1
    return rows


def build_report(root: Path) -> dict[str, Any]:
    context, snapshot = load_verified_snapshot(Path(root))
    teams = snapshot["teams"]
    events = snapshot["events"]
    weeks = sorted({event["weekIndex"] for event in events})
    # Confirmed departure in snapshot d55119854b4541c1. The opening
    # rating follows the outgoing GM, even if a successor takes over.
    departures = {("Madden 27", 1, 0): {"Cowboys": 3}}
    changed = departures.get((context.edition, context.csv_season_index, context.elo_source_week), {})
    user_path = Path(root) / "MEGA_users.csv"
    with user_path.open(encoding="utf-8-sig") as stream:
        vacant = {r["Team"] for r in csv.DictReader(stream) if not r["neonsportzUserName"].strip()}
    snapshot["sourceFiles"].append({"path":"MEGA_users.csv", "sha256":_sha256(user_path)})
    history = []
    for week in weeks:
        neutral = {team for team, first_week in changed.items() if first_week <= week}
        if week == weeks[-1]:
            neutral.update(vacant)
        history.append(
            {
                "weekIndex": week,
                "rows": power_period(teams, events, week, snapshot["eloRatings"],
                                     neutral),
            }
        )
    current_period = history[-1]
    current_rows = current_period["rows"]
    previous_rows = history[-2]["rows"] if len(history) > 1 else []
    previous_by_id = {row["id"]: row for row in previous_rows}
    elo_ratings = snapshot["eloRatings"]
    elo_ranks = snapshot["eloRanks"]
    for row in current_rows:
        row["eloRating"] = elo_ratings[row["team"]]
        row["eloRank"] = elo_ranks[row["team"]]
        row["rankVsStartingElo"] = row["eloRank"] - row["rank"] if row["rank"] is not None else None
        previous = previous_by_id.get(row["id"])
        row["previousRank"] = previous["rank"] if previous else None
        row["rankMovement"] = (
            previous["rank"] - row["rank"]
            if previous and previous["rank"] is not None and row["rank"] is not None
            else None
        )
        reasons = []
        if previous:
            for key, label in POWER_LABELS.items():
                old_z = previous["componentZ"].get(key)
                new_z = row["componentZ"].get(key)
                if old_z is None or new_z is None:
                    continue
                delta = (new_z - old_z) * POWER_WEIGHTS[key] / 100
                reasons.append((abs(delta), f"{label.lower()}: {delta:+.2f} вклада"))
        row["rankReasons"] = [reason for _magnitude, reason in sorted(reasons, reverse=True)[:2]]
        if not row["games"] and row["rank"] is not None:
            row["rankReasons"] = ["Только Force Win. До первого игрового матча — на 0,01 ниже последней команды с игровыми матчами."]
        elif not previous:
            row["rankReasons"] = ["Первый доступный срез сезона"]

    week_index = current_period["weekIndex"]
    week_games = [event for event in events if event["weekIndex"] == week_index]
    scheduled = snapshot["scheduleCountByWeek"].get(week_index, len(week_games))
    is_partial = len(week_games) < scheduled
    week_label = f"Неделя {week_index + 1}" + (" · частичная" if is_partial else "")
    return {
        "feature": "power",
        "schemaVersion": 1,
        "snapshotId": context.snapshot_id,
        "seasonIndex": context.csv_season_index,
        "weekIndex": week_index,
        "sources": snapshot["sourceFiles"],
        "limitations": [
            "Это экспериментальная игровая сила, отдельно от рейтинга состава и официальных standings.",
            "Сила соперника — средний win% соперников до каждой встречи; если прошлых игр нет, используется нейтральное 0.500.",
            "Разница ярдов за игру — прокси эффективности: в доступном источнике нет числа владений или розыгрышей.",
            "История мест реконструирована по результатам не позже конца указанной недели; это не архив сохранённых прогнозов.",
            "Выборка мала: один сезон и несколько первых недель; рейтинг чувствителен к весам и отдельным матчам.",
            "Force Win исключён для обеих команд из расчёта разницы очков.",
        ],
        "period": {
            "edition": context.edition,
            "seasonNumber": context.display_season,
            "calendarYear": context.calendar_year,
            "stage": "регулярный сезон",
            "weekLabel": week_label,
            "exportWeekIndex": context.export_week_index,
            "observedThroughWeekIndex": week_index,
            "partial": is_partial,
            "scheduledGames": scheduled,
            "capturedGames": len(week_games),
        },
        "sample": {
            "teams": len(teams),
            "capturedGamesThroughWeek": sum(event["weekIndex"] <= week_index for event in events),
            "includedGamesThroughWeek": sum(not _is_force_win(event) for event in events if event["weekIndex"] <= week_index),
            "forceWinGamesThroughWeek": sum(_is_force_win(event) for event in events if event["weekIndex"] <= week_index),
        },
        "weights": dict(POWER_WEIGHTS),
        "componentLabels": dict(POWER_LABELS),
        "rows": current_rows,
        "history": history,
        "previousWeekIndex": history[-2]["weekIndex"] if len(history) > 1 else None,
    }

"""Build an auditable opponent scouting report from the active local snapshot."""

from __future__ import annotations

from collections import defaultdict
import hashlib
import json
import math
from pathlib import Path
from typing import Any

from mega.inputs.csv import load_csv
from mega.experiments import forecast_week
from mega.inputs.cycle import CycleContext
from mega.inputs.evidence_bundle import evidence_source
from mega.inputs.games import flag, is_active_regular_season_game, is_force_win, is_regular_season_game
from mega.stats.performance import resolve_stat_identities


METRICS = {
    "pointsFor": {"label": "Очки набраны", "higherIsBetter": True, "unit": "очков"},
    "pointsAgainst": {"label": "Очки пропущены", "higherIsBetter": False, "unit": "очков"},
    "offPassYds": {"label": "Пасовые ярды нападения", "higherIsBetter": True, "unit": "ярдов"},
    "offRushYds": {"label": "Ярды выноса нападения", "higherIsBetter": True, "unit": "ярдов"},
    "offTotalYds": {"label": "Всего ярдов нападения", "higherIsBetter": True, "unit": "ярдов"},
    "defPassYds": {"label": "Пасовые ярды, пропущенные защитой", "higherIsBetter": False, "unit": "ярдов"},
    "defRushYds": {"label": "Ярды выноса, пропущенные защитой", "higherIsBetter": False, "unit": "ярдов"},
    "defTotalYds": {"label": "Всего ярдов, пропущенных защитой", "higherIsBetter": False, "unit": "ярдов"},
    "tODiff": {"label": "Разница потерь", "higherIsBetter": True, "unit": "потерь"},
}

PLAYER_FIELDS = {
    "passing": ("passYds", "passTDs", "passInts", "passAtt", "passComp", "passSacks"),
    "rushing": ("rushYds", "rushTDs", "rushAtt", "rushFum"),
    "receiving": ("recYds", "recTDs", "recCatches", "recDrops", "recYdsAfterCatch"),
    "defense": ("defTotalTackles", "defSacks", "defInts", "defForcedFum", "defDeflections"),
}


def sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def number(value: Any) -> float | None:
    if value is None or value == "":
        return None
    result = float(value)
    if not math.isfinite(result):
        raise ValueError("Игровой протокол содержит нечисловое или бесконечное значение")
    return result


def load_scout_evidence(
    root: Path,
    context: CycleContext,
) -> tuple[dict[str, Any], dict[str, dict[str, Any]], dict[str, dict[str, Any]],
           dict[str, dict[str, Any]], dict[str, dict[str, Any]], dict[str, list[str]], list[dict[str, Any]]]:
    """Load bound evidence while retaining score-only rows for missing protocols."""
    source = evidence_source(root)
    manifest = json.loads((source / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("schemaVersion") != 1 or manifest.get("csvSeasonIndex") != context.csv_season_index:
        raise ValueError("Игровые протоколы относятся к другому сезону или версии")
    if manifest.get("snapshotId") != context.snapshot_id:
        raise ValueError("Снимок игровых протоколов не совпадает с import_metadata.json")
    if int(manifest.get("calendarYear", -1)) != context.calendar_year:
        raise ValueError("Год игровых протоколов не совпадает с активным циклом")

    for relative, expected in manifest.get("inputHashes", {}).items():
        path = Path(relative)
        if path.is_absolute() or ".." in path.parts:
            raise ValueError(f"Небезопасный путь во входном манифесте: {relative}")
        if not (root / path).is_file() or sha256(root / path) != expected:
            raise ValueError(f"Снимок игровых протоколов устарел для {relative}")

    evidence_hashes = manifest.get("evidenceHashes")
    if not isinstance(evidence_hashes, dict):
        raise ValueError("В манифесте отсутствует inventory игровых протоколов")
    for relative, expected in evidence_hashes.items():
        path = Path(relative)
        if path.is_absolute() or ".." in path.parts:
            raise ValueError(f"Небезопасный путь в inventory протоколов: {relative}")
        member = source / path
        if member.is_file() and sha256(member) != expected:
            raise ValueError(f"Хеш игрового протокола не совпадает: {relative}")

    teams: dict[str, dict[str, Any]] = {}
    for team in load_csv(root / "MEGA_teams.csv"):
        if team.get("seasonIndex") != str(context.csv_season_index):
            continue
        name = team["displayName"]
        if name in teams:
            raise ValueError(f"В активном снимке повторяется команда: {name}")
        teams[name] = team
    games: dict[str, dict[str, Any]] = {}
    for game in load_csv(root / "MEGA_games.csv"):
        if not is_active_regular_season_game(game, context.csv_season_index):
            continue
        game_id = str(game["id"])
        if game_id in games:
            raise ValueError(f"В активном расписании повторяется игра: {game_id}")
        games[game_id] = game

    category_names = ("passing", "rushing", "receiving", "defense", "kicking", "punting")
    captures: dict[str, dict[str, Any]] = {}
    player_rows: dict[str, dict[str, Any]] = {}
    categories: dict[str, list[str]] = defaultdict(list)
    missing: list[dict[str, Any]] = []
    incomplete_sides: list[dict[str, Any]] = []
    for game_id, game in games.items():
        if game["status"] not in {"2", "3", "4"}:
            continue
        relative = f"games/{game_id}.json"
        path = source / relative
        if relative not in evidence_hashes or not path.is_file():
            missing.append({"gameId": game_id, "weekIndex": int(game["weekIndex"]),
                            "teams": [game["homeTeam"], game["awayTeam"]],
                            "reason": "verified game protocol is absent"})
            continue
        try:
            capture = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            missing.append({"gameId": game_id, "weekIndex": int(game["weekIndex"]),
                            "teams": [game["homeTeam"], game["awayTeam"]],
                            "reason": "verified game protocol is not valid JSON"})
            continue
        captured_game = capture.get("game", {})
        expected = {
            "pk": game_id, "gameId": game["gameId"], "seasonIndex": game["seasonIndex"],
            "stageIndex": game["stageIndex"], "weekIndex": game["weekIndex"],
            "homeScore": game["homeScore"], "awayScore": game["awayScore"], "status": game["status"],
        }
        if not isinstance(captured_game, dict) or any(captured_game.get(key) in (None, "") for key in expected):
            missing.append({"gameId": game_id, "weekIndex": int(game["weekIndex"]),
                            "teams": [game["homeTeam"], game["awayTeam"]],
                            "reason": "game identity in protocol is incomplete"})
            continue
        if any(str(captured_game.get(key)) != str(value) for key, value in expected.items()):
            raise ValueError(f"Captured game identity differs: {game_id}")
        if not capture.get("sourceUrl"):
            missing.append({"gameId": game_id, "weekIndex": int(game["weekIndex"]),
                            "teams": [game["homeTeam"], game["awayTeam"]],
                            "reason": "protocol source identity is absent"})
            continue
        if capture["sourceUrl"] != f"https://neonsportz.com/leagues/MEGA/games/{game_id}":
            raise ValueError(f"Captured game source differs: {game_id}")
        for key in ("home_fw", "away_fw", "is_superseded"):
            if key not in captured_game:
                missing.append({"gameId": game_id, "weekIndex": int(game["weekIndex"]),
                                "teams": [game["homeTeam"], game["awayTeam"]],
                                "reason": f"game flag {key} is absent from protocol"})
                break
            if flag(captured_game.get(key, "")) != flag(game[key]):
                raise ValueError(f"Captured game flag differs: {game_id}/{key}")
        else:
            pass
        if any(issue["gameId"] == game_id for issue in missing):
            continue

        raw_sides = capture.get("sides") if isinstance(capture.get("sides"), dict) else {}
        normalized_sides = {}
        for side in ("home", "away"):
            team_name = game[side + "Team"]
            raw_side = raw_sides.get(side)
            if not isinstance(raw_side, dict):
                incomplete_sides.append({"gameId": game_id, "team": team_name,
                                         "reason": "team protocol is absent"})
                normalized_sides[side] = {"team": team_name, "teamStats": {}, "players": {},
                                          "categories": {name: [] for name in category_names}}
                continue
            if raw_side.get("team") != team_name:
                raise ValueError(f"Captured game side differs: {game_id}/{side}")
            team_stats = raw_side.get("teamStats") if isinstance(raw_side.get("teamStats"), dict) else {}
            for key, expected_value in (("game", game_id), ("weekIndex", game["weekIndex"])):
                actual = team_stats.get(key)
                if actual is not None and str(actual) != str(expected_value):
                    raise ValueError(f"Team statistic belongs to another game: {game_id}/{team_name}")
            if not team_stats or any(team_stats.get(key) in (None, "") for key in ("game", "weekIndex")):
                incomplete_sides.append({"gameId": game_id, "team": team_name,
                                         "reason": "team statistic identity is incomplete"})
                team_stats = {}

            raw_players = raw_side.get("players") if isinstance(raw_side.get("players"), dict) else {}
            raw_categories = raw_side.get("categories") if isinstance(raw_side.get("categories"), dict) else {}
            normalized_players = {}
            normalized_categories = {name: [] for name in category_names}
            for category in category_names:
                if category not in raw_categories:
                    incomplete_sides.append({"gameId": game_id, "team": team_name,
                                             "reason": f"{category} inventory is absent"})
                    continue
                raw_ids = raw_categories.get(category, [])
                if not isinstance(raw_ids, list):
                    incomplete_sides.append({"gameId": game_id, "team": team_name,
                                             "reason": f"{category} inventory is incomplete"})
                    continue
                if len(raw_ids) != len(set(raw_ids)):
                    raise ValueError(f"Duplicate player-stat identity in category: {game_id}/{category}")
                for raw_id in raw_ids:
                    row_id = str(raw_id)
                    row = raw_players.get(raw_id, raw_players.get(row_id))
                    if not isinstance(row, dict):
                        incomplete_sides.append({"gameId": game_id, "team": team_name,
                                                 "reason": f"{category} player row is absent"})
                        continue
                    identity_fields = ("id", "playerId", "statId", "game", "team", "seasonIndex", "stageIndex", "weekIndex")
                    if any(row.get(key) in (None, "") for key in identity_fields):
                        incomplete_sides.append({"gameId": game_id, "team": team_name,
                                                 "reason": f"{category} player identity is incomplete"})
                        continue
                    if (str(row.get("id")) != row_id or str(row.get("game")) != game_id
                            or row.get("team") != team_name
                            or str(row.get("seasonIndex")) != str(context.csv_season_index)
                            or str(row.get("stageIndex")) != "1"
                            or str(row.get("weekIndex")) != str(game["weekIndex"])):
                        raise ValueError(f"Player statistic belongs to another game: {game_id}/{row_id}")
                    if row.get("game_is_superseded") is not None and flag(row["game_is_superseded"]):
                        continue
                    previous = player_rows.get(row_id)
                    if previous is not None and previous != row:
                        raise ValueError(f"Duplicate or conflicting player-stat row: {row_id}")
                    player_rows[row_id] = row
                    normalized_players[row_id] = row
                    normalized_categories[category].append(row_id)
                    categories[category].append(row_id)
            normalized_sides[side] = {"team": team_name, "teamStats": team_stats,
                                      "players": normalized_players, "categories": normalized_categories}
        captures[game_id] = {"sides": normalized_sides}

    return manifest, games, teams, captures, player_rows, categories, [
        {"type": "missing_protocol", **item} for item in missing
    ] + [{"type": "incomplete_side", **item} for item in incomplete_sides]


def _averages(games: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    result = {}
    for metric in METRICS:
        values = [game["values"].get(metric) for game in games]
        values = [value for value in values if value is not None]
        result[metric] = {
            "total": round(sum(values), 4) if values else None,
            "perGame": round(sum(values) / len(values), 4) if values else None,
            "sampleSize": len(values),
            "missingReason": None if values else "нет доступных числовых значений в игровых протоколах",
        }
    return result


def _schedule(games: dict[str, dict[str, Any]], team_names: set[str], next_week: int) -> dict[str, dict[str, Any] | None]:
    upcoming: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for game in games.values():
        if (game["status"] != "1" or flag(game["is_superseded"])
                or not is_regular_season_game(game) or int(game["weekIndex"]) < next_week):
            continue
        home, away = game["homeTeam"], game["awayTeam"]
        if home not in team_names or away not in team_names:
            continue
        for team, opponent in ((home, away), (away, home)):
            upcoming[team].append({
                "opponent": opponent,
                "weekIndex": int(game["weekIndex"]),
                "gameId": str(game["id"]),
            })
    result = {}
    for team in team_names:
        options = sorted(upcoming.get(team, []), key=lambda item: (item["weekIndex"], item["gameId"]))
        result[team] = options[0] if options else None
    return result


def _team_game(game: dict[str, Any], capture: dict[str, Any], team: str) -> dict[str, Any]:
    side = "home" if game["homeTeam"] == team else "away"
    other = "away" if side == "home" else "home"
    team_stats = capture.get("sides", {}).get(side, {}).get("teamStats", {})
    points_for = number(game[side + "Score"])
    points_against = number(game[other + "Score"])
    values = {metric: number(team_stats.get(metric)) for metric in METRICS
              if metric not in {"pointsFor", "pointsAgainst"}}
    values["pointsFor"] = points_for
    values["pointsAgainst"] = points_against
    outcome = "W" if points_for > points_against else "L" if points_for < points_against else "T"
    return {
        "id": str(game["id"]),
        "weekIndex": int(game["weekIndex"]),
        "opponent": game[other + "Team"],
        "outcome": outcome,
        "values": values,
    }


def _league_comparison(profiles: dict[str, dict[str, Any]]) -> None:
    for metric, definition in METRICS.items():
        values = [(team, profile["metrics"][metric]["perGame"])
                  for team, profile in profiles.items()
                  if profile["metrics"][metric]["perGame"] is not None]
        league_mean = sum(value for _, value in values) / len(values) if values else None
        descending = definition["higherIsBetter"]
        ordered = sorted((value for _, value in values), reverse=descending)
        for team, profile in profiles.items():
            item = profile["metrics"][metric]
            item["leagueMeanPerTeam"] = round(league_mean, 4) if league_mean is not None else None
            item["leagueTeamCount"] = len(values)
            value = item["perGame"]
            if value is None:
                item["differenceFromLeague"] = None
                item["leagueRank"] = None
            else:
                item["differenceFromLeague"] = round(value - league_mean, 4)
                better = sum((x > value if descending else x < value) for x in ordered)
                item["leagueRank"] = better + 1


def _findings(metrics: dict[str, dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    strengths, risks = [], []
    for metric, definition in METRICS.items():
        item = metrics[metric]
        rank = item["leagueRank"]
        if rank is None:
            continue
        finding = {
            "metric": metric,
            "label": definition["label"],
            "unit": definition["unit"],
            "teamPerGame": item["perGame"],
            "leagueMeanPerTeam": item["leagueMeanPerTeam"],
            "differenceFromLeague": item["differenceFromLeague"],
            "leagueRank": rank,
            "leagueTeamCount": item["leagueTeamCount"],
            "sampleSize": item["sampleSize"],
        }
        good = rank <= 8
        bad = rank >= 25
        if good:
            strengths.append(finding)
        if bad:
            risks.append(finding)
    strengths.sort(key=lambda item: (item["leagueRank"], item["metric"]))
    risks.sort(key=lambda item: (-item["leagueRank"], item["metric"]))
    return strengths[:4], risks[:4]


def _current_roster(root: Path, team_names: set[str]) -> dict[str, dict[str, dict[str, str]]]:
    roster: dict[str, dict[str, dict[str, str]]] = {team: {} for team in team_names}
    for row in load_csv(root / "MEGA_players.csv"):
        team = row.get("team", "")
        roster_id = row.get("rosterId", "")
        if (team not in roster or not roster_id or row.get("isRetired", "False").lower() == "true"
                or row.get("isFreeAgent", "False").lower() == "true"
                or row.get("isActive", "True").lower() != "true"):
            continue
        if roster_id in roster[team]:
            raise ValueError(f"В текущем составе повторяется rosterId {roster_id}: {team}")
        roster[team][roster_id] = {
            "name": row.get("fullName") or row.get("cleanName") or roster_id,
            "position": row.get("position", ""),
        }
    return roster


def _player_profiles(
    games: dict[str, dict[str, Any]],
    captures: dict[str, dict[str, Any]],
    team_names: set[str],
    current_roster: dict[str, dict[str, dict[str, str]]],
    player_rows: dict[str, dict[str, Any]],
    categories: dict[str, list[str]],
    discarded: set[str],
) -> dict[str, dict[str, dict[str, Any]]]:
    totals: dict[str, dict[str, dict[str, Any]]] = {team: {} for team in team_names}
    for category, fields in PLAYER_FIELDS.items():
        for row_id in categories[category]:
            if row_id in discarded:
                continue
            row = player_rows[row_id]
            game_id = str(row["game"])
            game = games[game_id]
            if is_force_win(game):
                continue
            team = row["team"]
            player_id = str(row["playerId"])
            if team not in team_names or player_id not in current_roster[team]:
                continue
            player = totals[team].setdefault(player_id, {
                "playerId": player_id,
                "name": current_roster[team][player_id]["name"] or row.get("playerName", player_id),
                "position": current_roster[team][player_id]["position"] or row.get("position", ""),
                "categories": {},
            })
            bucket = player["categories"].setdefault(category, {
                "games": set(),
                "totals": {field: 0.0 for field in fields},
                "missing": {field: 0 for field in fields},
            })
            bucket["games"].add(game_id)
            for field in fields:
                value = number(row.get(field))
                if value is None:
                    bucket["missing"][field] += 1
                else:
                    bucket["totals"][field] += value

    leaders_by_team: dict[str, dict[str, dict[str, Any] | None]] = {team: {} for team in team_names}
    reasons_by_team: dict[str, dict[str, str | None]] = {team: {} for team in team_names}
    leader_specs = (
        ("QB", "passing", "passYds", "Пасующий лидер", "ярдов"),
        ("RB", "rushing", "rushYds", "Лидер выноса", "ярдов"),
        ("WR", "receiving", "recYds", "Лидер приёма", "ярдов"),
        ("TACKLES", "defense", "defTotalTackles", "Лидер по тэклам", "тэклов"),
        ("SACKS", "defense", "defSacks", "Лидер по sacks", "sacks"),
        ("INT", "defense", "defInts", "Лидер по interceptions", "перехватов"),
    )
    for team in team_names:
        for key, category, field, label, unit in leader_specs:
            candidates = []
            denominator = 0.0
            complete = True
            for player in totals[team].values():
                bucket = player["categories"].get(category)
                if not bucket:
                    continue
                if bucket["missing"][field]:
                    complete = False
                    continue
                value = bucket["totals"][field]
                denominator += value
                if value > 0:
                    candidates.append((value, player, bucket))
            candidates.sort(key=lambda item: (-item[0], item[1]["name"].casefold(), item[1]["playerId"]))
            if not candidates or not complete:
                leaders_by_team[team][key] = None
                reasons_by_team[team][key] = (
                    "неполный протокол игрока не позволяет ранжировать лидера"
                    if not complete else "в доступных протоколах нет положительного значения"
                )
                continue
            value, player, bucket = candidates[0]
            leader = {
                "id": player["playerId"],
                "name": player["name"],
                "position": player["position"],
                "category": category,
                "label": label,
                "stat": field,
                "total": round(value, 4),
                "unit": unit,
                "sampleSize": len(bucket["games"]),
                "teamCategoryTotal": round(denominator, 4),
                "sharePercent": round(value / denominator * 100, 2) if denominator > 0 else None,
                "shareDescription": {
                    "passing": "пасовых ярдов по протоколам игроков",
                    "rushing": "ярдов выноса по протоколам игроков",
                    "receiving": "ярдов приёма по протоколам игроков",
                    "defense": "показателя по протоколам игроков",
                }[category],
            }
            leaders_by_team[team][key] = leader
            reasons_by_team[team][key] = None
    return leaders_by_team, reasons_by_team


def _form(team_games: list[dict[str, Any]]) -> dict[str, Any]:
    ordered = sorted(team_games, key=lambda item: (item["weekIndex"], item["id"]))
    recent = ordered[-3:]
    previous = ordered[-6:-3]
    recent_averages = _averages(recent)
    previous_averages = _averages(previous)
    comparison_ready = len(recent) == 3 and len(previous) == 3
    games_needed = max(0, 6 - len(ordered))
    changes = {}
    for metric in METRICS:
        current = recent_averages[metric]["perGame"]
        past = previous_averages[metric]["perGame"] if comparison_ready else None
        changes[metric] = {
            "recentPerGame": current,
            "previousPerGame": past,
            "difference": round(current - past, 4) if current is not None and past is not None else None,
            "recentSampleSize": recent_averages[metric]["sampleSize"],
            "previousSampleSize": previous_averages[metric]["sampleSize"] if comparison_ready else 0,
            "missingReason": None if current is not None and past is not None else (
                f"для сравнения трёх игр с тремя не хватает {games_needed} игр"
                if not comparison_ready else "для сравнения нужны числовые значения обоих отрезков"
            ),
        }
    return {
        "recentGames": recent,
        "recentSampleSize": len(recent),
        "previousGames": previous,
        "previousSampleSize": len(previous) if comparison_ready else 0,
        "availableEarlierGames": len(previous),
        "comparisonReady": comparison_ready,
        "gamesNeeded": games_needed,
        "changes": changes,
    }


def _team_profile(
    team: str,
    team_games: list[dict[str, Any]],
    leaders: dict[str, dict[str, Any] | None],
    leader_reasons: dict[str, str | None],
) -> dict[str, Any]:
    split = {}
    for outcome in ("W", "L", "T"):
        values = [game for game in team_games if game["outcome"] == outcome]
        split[outcome] = {"games": len(values), "metrics": _averages(values)}
    wins = split["W"]["games"]
    losses = split["L"]["games"]
    differences = {}
    for metric in METRICS:
        win_value = split["W"]["metrics"][metric]["perGame"]
        loss_value = split["L"]["metrics"][metric]["perGame"]
        differences[metric] = {
            "winsPerGame": win_value,
            "lossesPerGame": loss_value,
            "difference": round(win_value - loss_value, 4) if win_value is not None and loss_value is not None else None,
            "winSampleSize": split["W"]["metrics"][metric]["sampleSize"],
            "lossSampleSize": split["L"]["metrics"][metric]["sampleSize"],
            "missingReason": None if win_value is not None and loss_value is not None else "для сравнения нужны и победы, и поражения",
        }
    return {
        "team": team,
        "sampleSize": len(team_games),
        "record": {"wins": wins, "losses": losses, "ties": split["T"]["games"]},
        "metrics": _averages(team_games),
        "outcomeSplits": split,
        "winLossDifferences": differences,
        "form": _form(team_games),
        "keyPlayers": leaders,
        "keyPlayerReasons": leader_reasons,
        "strengths": [],
        "risks": [],
    }


def build_report(root: Path) -> dict[str, Any]:
    """Validate the active snapshot, then build a report from its verified evidence."""
    root = Path(root).resolve()
    metadata_path = root / "docs/data/import_metadata.json"
    context = CycleContext.from_file(metadata_path, root)
    source = evidence_source(root)
    evidence_manifest, games, teams, captures, player_rows, categories, protocol_issues = load_scout_evidence(
        root, context
    )

    team_names = set(teams)
    if not team_names:
        raise ValueError("В активном снимке нет команд для скаутинга")
    by_team: dict[str, list[dict[str, Any]]] = {team: [] for team in team_names}
    for game_id, game in games.items():
        if game["status"] not in {"2", "3", "4"} or is_force_win(game):
            continue
        for team in (game["homeTeam"], game["awayTeam"]):
            if team in by_team:
                by_team[team].append(_team_game(game, captures.get(game_id, {}), team))

    for team_games in by_team.values():
        team_games.sort(key=lambda item: (item["weekIndex"], item["id"]))

    roster = _current_roster(root, team_names)
    discarded, corrections = resolve_stat_identities(player_rows, source, teams, evidence_manifest)
    player_leaders, player_reasons = _player_profiles(
        games, captures, team_names, roster, player_rows, categories, discarded
    )
    profiles = {team: _team_profile(team, by_team[team], player_leaders[team], player_reasons[team])
                for team in team_names}
    _league_comparison(profiles)
    for profile in profiles.values():
        profile["strengths"], profile["risks"] = _findings(profile["metrics"])

    schedule = _schedule(games, team_names, forecast_week(context) - 1)
    rows = []
    for team in sorted(team_names, key=str.casefold):
        profile = profiles[team]
        profile["id"] = f"team:{team}"
        profile["nextOpponent"] = schedule[team]
        rows.append(profile)

    completed_games = [game for game in games.values() if game["status"] in {"2", "3", "4"}]
    eligible_games = [game for game in completed_games if not is_force_win(game)]
    excluded_force_wins = sum(
        1 for game in completed_games if is_force_win(game)
    )
    source_paths = [
        metadata_path,
        root / "MEGA_games.csv",
        root / "MEGA_teams.csv",
        root / "MEGA_players.csv",
        root / "data/performance_evidence/manifest.json",
    ]
    bundle_path = root / "data/performance_evidence/snapshot.tar.gz"
    if bundle_path.is_file():
        source_paths.append(bundle_path)
    sources = [{"path": path.relative_to(root).as_posix(), "sha256": sha256(path)} for path in source_paths]
    limitations = [
        "Экспериментальная сводка описывает игровые результаты и протоколы; она не выводит схемы, маршруты или тактические намерения.",
        "Force Win исключён для обеих команд из всех показателей выступления; официальные результаты при этом не переопределяются.",
        "Сильные и слабые стороны означают места в верхней или нижней четверти текущей лиги; это описательная эвристика, а не прогноз.",
        "Игроки показываются по текущему составу. Их игровые протоколы очищаются от подтверждённых дублей через историю смены команды.",
        "Сравнение формы требует двух отрезков до трёх игр. При меньшей истории показывается доступный отрезок и причина отсутствия дельты.",
    ]
    if corrections:
        limitations.append(f"Из игровой выборки удалено {len(corrections)} подтверждённых копий player-stat записей после обменов.")
    missing_protocols = [issue for issue in protocol_issues if issue["type"] == "missing_protocol"]
    incomplete_sides = [issue for issue in protocol_issues if issue["type"] == "incomplete_side"]
    if protocol_issues:
        limitations.append(
            f"Найдены неполные игровые протоколы: матчей без протокола {len(missing_protocols)}, "
            f"неполных командных сторон {len(incomplete_sides)}. Счёт доступен из CSV, "
            "а отсутствующие yardage/player-метрики показаны без подстановки нулей."
        )
    return {
        "feature": "scout",
        "schemaVersion": 1,
        "snapshotId": context.snapshot_id,
        "seasonIndex": context.csv_season_index,
        "weekIndex": forecast_week(context) - 1,
        "edition": context.edition,
        "seasonNumber": context.display_season,
        "calendarYear": context.calendar_year,
        "nextScheduledWeek": forecast_week(context),
        "coverage": {
            "completedProtocolGames": len(captures),
            "completedGames": len(completed_games),
            "eligibleGames": len(eligible_games),
            "forceWinsExcluded": excluded_force_wins,
            "missingProtocolGames": len(missing_protocols),
            "incompleteProtocolSides": len(incomplete_sides),
            "teams": len(team_names),
            "historicalPlayerRowsDiscarded": len(discarded),
        },
        "protocolIssues": protocol_issues,
        "metrics": METRICS,
        "sources": sources,
        "limitations": limitations,
        "rows": rows,
    }

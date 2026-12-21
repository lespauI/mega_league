"""Player races and team dependence from the validated active snapshot.

Award indexes in this module are experimental comparisons to the median
per-game production at the player's position. They are descriptive rankings,
not an official MVP formula.
"""
from __future__ import annotations

import hashlib
import json
import math
import statistics
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from mega.inputs.csv import load_csv
from mega.inputs.cycle import CycleContext
from mega.inputs.games import is_active_regular_season_game, is_force_win
from mega.inputs.identity import normalize_team_display
from mega.inputs.performance import load_csv as load_performance_csv


STAT_FILES = {
    "passing": "MEGA_passing.csv",
    "rushing": "MEGA_rushing.csv",
    "receiving": "MEGA_receiving.csv",
    "defense": "MEGA_defense.csv",
}
OFFENSE_POSITIONS = {"QB": "QB", "HB": "RB", "RB": "RB", "FB": "RB", "WR": "WR", "TE": "TE"}


def _number(row: dict[str, Any], key: str) -> float:
    try:
        value = float(row.get(key) or 0)
    except (TypeError, ValueError):
        return 0.0
    return value if math.isfinite(value) else 0.0


def _integer(value: Any) -> int | None:
    try:
        return int(float(value)) if value not in (None, "") else None
    except (TypeError, ValueError):
        return None


def _round(value: float | None, digits: int = 2) -> float | None:
    return round(value, digits) if value is not None and math.isfinite(value) else None


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _source(path: Path, root: Path, row_count: int | None = None) -> dict[str, Any]:
    item: dict[str, Any] = {"path": path.relative_to(root).as_posix(), "sha256": _digest(path)}
    if row_count is not None:
        item["rows"] = row_count
    return item


def _load_stat_rows(root: Path, filename: str) -> list[dict[str, Any]]:
    """Use validated adjusted inputs, or raw totals only when no adjustment applies."""
    path = root / filename
    try:
        return load_performance_csv(path)
    except FileNotFoundError:
        manifest_path = root / "output/performance/manifest.json"
        if not manifest_path.is_file():
            raise
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if manifest.get("excludedGames", 0) != 0 or manifest.get("tradeCorrections"):
            raise ValueError("Verified adjusted player-stat cache is missing; restore it or rebuild performance inputs")
        expected = manifest.get("inputHashes", {}).get(filename)
        if not expected or _digest(path) != expected:
            raise ValueError(f"Performance manifest does not validate unchanged source totals for {filename}")
        return load_csv(path)


def active_team_games(game_rows: list[dict[str, Any]], season_index: int) -> tuple[dict[str, int], dict[int, dict[str, int]]]:
    """Count completed regular-season games, excluding replaced and Force Win games."""
    per_team: Counter[str] = Counter()
    per_week: dict[int, Counter[str]] = defaultdict(Counter)
    for game in game_rows:
        if not is_active_regular_season_game(game, season_index):
            continue
        if str(game.get("status", "")).strip() not in {"2", "3", "4"}:
            continue
        if is_force_win({"home_fw": game.get("home_fw", "False"), "away_fw": game.get("away_fw", "False")}):
            continue
        week = _integer(game.get("weekIndex"))
        if week is None:
            continue
        for side in ("homeTeam", "awayTeam"):
            team = normalize_team_display(game.get(side, ""))
            if team:
                per_team[team] += 1
                per_week[week][team] += 1
    return dict(per_team), {week: dict(counts) for week, counts in per_week.items()}


def _new_category() -> dict[str, Any]:
    return {"games": 0.0, "values": defaultdict(float)}


def _aggregate_stats(root: Path) -> dict[str, dict[str, Any]]:
    """Aggregate each season category by stable roster ID and historical team."""
    players: dict[str, dict[str, Any]] = {}
    for category, filename in STAT_FILES.items():
        for row in _load_stat_rows(root, filename):
            roster_id = str(row.get("player__rosterId", "")).strip()
            team = normalize_team_display(row.get("team__displayName", ""))
            if not roster_id or not team:
                continue
            player = players.setdefault(roster_id, {
                "id": roster_id,
                "names": Counter(),
                "positions": Counter(),
                "teams": {},
                "category_totals": {key: _new_category() for key in STAT_FILES},
            })
            name = str(row.get("player__fullName", "")).strip()
            position = str(row.get("player__position", "")).strip().upper()
            if name:
                player["names"][name] += 1
            if position:
                player["positions"][position] += 1
            team_categories = player["teams"].setdefault(team, {key: _new_category() for key in STAT_FILES})
            category_row = team_categories[category]
            category_row["games"] = max(category_row["games"], _number(row, "gamesPlayed"))
            for key, value in row.items():
                if key.startswith(("passTotal", "rushTotal", "recTotal", "defTotal")):
                    category_row["values"][key] += _number(row, key)
                    player["category_totals"][category]["values"][key] += _number(row, key)
            player["category_totals"][category]["games"] += _number(row, "gamesPlayed")
    return players


def _position_for(player: dict[str, Any], roster: dict[str, Any]) -> str:
    roster_position = str(roster.get("position", "")).strip().upper()
    if roster_position:
        return roster_position
    return player["positions"].most_common(1)[0][0] if player["positions"] else "?"


def _player_games(player: dict[str, Any]) -> tuple[int, dict[str, int]]:
    by_team: dict[str, int] = {}
    for team, categories in player["teams"].items():
        by_team[team] = int(max((category["games"] for category in categories.values()), default=0))
    return sum(by_team.values()), by_team


def _totals(player: dict[str, Any]) -> dict[str, float]:
    names = (
        "passTotalAtt", "passTotalComp", "passTotalYds", "passTotalTDs", "passTotalInts", "passTotalSacks",
        "rushTotalAtt", "rushTotalYds", "rushTotalTDs", "rushTotalFum",
        "recTotalCatches", "recTotalYds", "recTotalTDs", "recTotalDrops",
        "defTotalTackles", "defTotalSacks", "defTotalInts", "defTotalForcedFum", "defTotalFumRec", "defTotalTDs",
    )
    return {name: float(player["category_totals"][category]["values"].get(name, 0.0))
            for category, prefix in (("passing", "passTotal"), ("rushing", "rushTotal"), ("receiving", "recTotal"), ("defense", "defTotal"))
            for name in names if name.startswith(prefix)}


def _scores(position: str, values: dict[str, float]) -> tuple[float, float]:
    """Return transparent experimental offense and defense totals."""
    offense = 0.0
    if position == "QB":
        offense = (values["passTotalYds"] + 20 * values["passTotalTDs"] - 35 * values["passTotalInts"]
                   - 5 * values["passTotalSacks"] + values["rushTotalYds"] + 20 * values["rushTotalTDs"]
                   - 25 * values["rushTotalFum"])
    elif position in {"HB", "RB", "FB"}:
        offense = (values["rushTotalYds"] + 20 * values["rushTotalTDs"] - 25 * values["rushTotalFum"]
                   + values["recTotalYds"] + 20 * values["recTotalTDs"] + 5 * values["recTotalCatches"])
    elif position in {"WR", "TE"}:
        offense = (values["recTotalYds"] + 20 * values["recTotalTDs"] + 5 * values["recTotalCatches"]
                   + values["rushTotalYds"] + 20 * values["rushTotalTDs"] - 25 * values["rushTotalFum"])
    defense = (10 * values["defTotalTackles"] + 25 * values["defTotalSacks"] + 30 * values["defTotalInts"]
               + 15 * values["defTotalForcedFum"] + 12 * values["defTotalFumRec"] + 40 * values["defTotalTDs"])
    return offense, defense


def _median_index(rows: list[dict[str, Any]], score_key: str, grouping: str) -> None:
    groups: dict[str, list[float]] = defaultdict(list)
    for row in rows:
        if row.get(score_key) is not None and row[score_key] > 0:
            groups[str(row[grouping])].append(float(row[score_key]))
    medians = {group: statistics.median(values) for group, values in groups.items()}
    index_key = score_key.removesuffix("PerGame") + "Index"
    for row in rows:
        median = medians.get(str(row[grouping]))
        value = row.get(score_key)
        row[index_key] = _round(100 * value / median) if median and value is not None and value > 0 else None


def _ranked(items: list[dict[str, Any]], score_key: str, limit: int = 12) -> list[dict[str, Any]]:
    eligible = [row for row in items if row.get(score_key) is not None]
    eligible.sort(key=lambda row: (-float(row[score_key]), str(row["name"]).casefold(), str(row["id"])))
    result = []
    previous_score: float | None = None
    current_rank = 0
    for index, row in enumerate(eligible, start=1):
        score = float(row[score_key])
        if previous_score is None or not math.isclose(score, previous_score, rel_tol=1e-10, abs_tol=1e-9):
            current_rank = index
        previous_score = score
        if len(result) >= limit:
            break
        result.append({**row, "rank": current_rank})
    return result


def _team_dependency(players: dict[str, dict[str, Any]], team_games: dict[str, int]) -> list[dict[str, Any]]:
    specs = (
        ("passAttempts", "Бросковые попытки", "passTotalAtt", "passing"),
        ("rushAttempts", "Выносные попытки", "rushTotalAtt", "rushing"),
        ("receptions", "Приёмы", "recTotalCatches", "receiving"),
        ("offenseYards", "Ярды атаки: пас QB + вынос", "__offenseYards", "combined"),
        ("receivingYards", "Ярды на приёме", "recTotalYds", "receiving"),
        ("offenseTDs", "TD атаки: пас QB + вынос", "__offenseTDs", "combined"),
        ("receivingTDs", "TD на приёме", "recTotalTDs", "receiving"),
    )
    output: list[dict[str, Any]] = []
    all_teams = sorted({team for player in players.values() for team in player["teams"]})
    for team in all_teams:
        team_rows = []
        for player_id, player in players.items():
            team_stats = player["teams"].get(team)
            if not team_stats:
                continue
            values: dict[str, float] = {}
            for category in STAT_FILES:
                values.update(team_stats[category]["values"])
            values["__offenseYards"] = values.get("passTotalYds", 0.0) + values.get("rushTotalYds", 0.0)
            values["__offenseTDs"] = values.get("passTotalTDs", 0.0) + values.get("rushTotalTDs", 0.0)
            name = player["names"].most_common(1)[0][0] if player["names"] else player_id
            team_rows.append({"id": player_id, "name": name, "values": values})
        for metric, label, field, category in specs:
            contributions = []
            for player in team_rows:
                if category == "passing" and not player["values"].get("passTotalAtt", 0):
                    continue
                if category == "rushing" and not player["values"].get("rushTotalAtt", 0):
                    continue
                amount = player["values"].get(field, 0.0)
                if amount > 0:
                    contributions.append((player, amount))
            total = sum(amount for _, amount in contributions)
            contributions.sort(key=lambda item: (-item[1], item[0]["name"].casefold(), item[0]["id"]))
            if not contributions or total <= 0:
                output.append({
                    "id": f"{team}:{metric}:none", "team": team, "metric": metric, "label": label,
                    "rank": None, "playerId": None, "player": None, "value": None, "share": None,
                    "teamTotal": _round(total), "teamGames": team_games.get(team, 0), "reason": "Нет положительного знаменателя в сезонных статах.",
                })
                continue
            previous_share: float | None = None
            current_rank = 0
            for index, (player, amount) in enumerate(contributions[:3], start=1):
                share = amount / total
                if previous_share is None or not math.isclose(share, previous_share, rel_tol=1e-10, abs_tol=1e-9):
                    current_rank = index
                previous_share = share
                output.append({
                    "id": f"{team}:{metric}:{player['id']}", "team": team, "metric": metric, "label": label,
                    "rank": current_rank, "playerId": player["id"], "player": player["name"],
                    "value": _round(amount), "share": _round(share * 100), "teamTotal": _round(total),
                    "teamGames": team_games.get(team, 0), "reason": None,
                })
    return output


def season_points(root):
    from mega.experiments.awards.backtest import compare
    from mega.experiments.awards.report import load_inputs
    totals = Counter()
    for _, _, _, ranked, _, _ in compare(load_inputs(root)):
        for player in ranked:
            totals[player["id"]] += player["score"]
    return totals


def build_report(root: Path, *, weekly_points=None) -> dict[str, Any]:
    """Build the deterministic report model after validating cycle hashes."""
    root = Path(root).resolve()
    context = CycleContext.from_file(root / "docs/data/import_metadata.json", root)
    if weekly_points is None:
        weekly_points = season_points(root)
    roster_rows = load_csv(root / "MEGA_players.csv")
    roster_by_id: dict[str, dict[str, Any]] = {}
    for row in roster_rows:
        player_id = str(row.get("rosterId", "")).strip()
        if not player_id:
            continue
        if player_id in roster_by_id:
            raise ValueError(f"Duplicate current rosterId: {player_id}")
        roster_by_id[player_id] = row

    game_rows = load_csv(root / "MEGA_games.csv")
    team_games, _ = active_team_games(game_rows, context.csv_season_index)
    force_win_games = sum(
        1 for game in game_rows
        if is_active_regular_season_game(game, context.csv_season_index)
        and str(game.get("status", "")).strip() in {"2", "3", "4"}
        and is_force_win({"home_fw": game.get("home_fw", "False"), "away_fw": game.get("away_fw", "False")})
    )
    raw_stats = _aggregate_stats(root)
    total_games = sum(team_games.values()) // 2
    current_week = context.export_week_index
    scheduled_this_week = [
        game for game in game_rows
        if is_active_regular_season_game(game, context.csv_season_index)
        and _integer(game.get("weekIndex")) == current_week
    ]
    completed_this_week = [game for game in scheduled_this_week if str(game.get("status", "")).strip() in {"2", "3", "4"}]
    week_progress = {
        "weekIndex": current_week,
        "scheduledGames": len(scheduled_this_week),
        "completedGames": len(completed_this_week),
        "isPartial": len(completed_this_week) < len(scheduled_this_week),
    }

    rows: list[dict[str, Any]] = []
    multi_team_count = 0
    no_ovr_count = 0
    rookie_count = 0
    position_sources = Counter()
    for player_id, player in raw_stats.items():
        roster = roster_by_id.get(player_id, {})
        name = str(roster.get("fullName", "")).strip() or (player["names"].most_common(1)[0][0] if player["names"] else f"Игрок {player_id}")
        position = _position_for(player, roster)
        position_sources["roster" if roster.get("position") else "stats"] += 1
        current_team = normalize_team_display(roster.get("team", ""))
        stats_teams = sorted(player["teams"])
        if len(stats_teams) > 1:
            multi_team_count += 1
        if not current_team:
            current_team = " / ".join(stats_teams)
        sample_games, player_team_games = _player_games(player)
        eligible_team_games = sum(team_games.get(team, 0) for team in player_team_games)
        threshold = min(eligible_team_games, max(2, math.ceil(eligible_team_games * 0.5))) if eligible_team_games else 0
        values = _totals(player)
        offense_score, defense_score = _scores(position, values)
        # A player can appear in more than one offense category in a game; use
        # the per-team maximum so samples are not added across passing/rushing/receiving.
        offense_games = sum(int(max(player["teams"][team][cat]["games"] for cat in ("passing", "rushing", "receiving")))
                            for team in player["teams"])
        defense_games = sum(int(player["teams"][team]["defense"]["games"]) for team in player["teams"])
        relevant_offense_games = offense_games or (sample_games if offense_score != 0 else 0)
        relevant_defense_games = defense_games or (sample_games if defense_score != 0 else 0)
        off_per_game = offense_score / relevant_offense_games if relevant_offense_games else None
        def_per_game = defense_score / relevant_defense_games if relevant_defense_games else None
        rookie_year = _integer(roster.get("rookieYear"))
        years_pro = _integer(roster.get("yearsPro"))
        is_rookie = rookie_year == context.calendar_year if rookie_year is not None else years_pro == 0
        rookie_count += int(is_rookie)
        ovr = _integer(roster.get("playerBestOvr"))
        no_ovr_count += int(ovr is None)
        rows.append({
            "id": player_id, "name": name, "position": position, "team": current_team,
            "statsTeams": stats_teams, "ovr": ovr, "rookie": is_rookie,
            "sampleGames": sample_games, "thresholdGames": threshold,
            "eligible": sample_games >= threshold if threshold else False,
            "offenseScore": _round(offense_score), "offensePerGame": _round(off_per_game),
            "offenseIndex": None, "defenseScore": _round(defense_score), "defensePerGame": _round(def_per_game),
            "defenseIndex": None, "mvpIndex": None,
            "stats": {key: _round(value) for key, value in values.items()},
            "teamGamesByStint": player_team_games,
            "nullReasons": {
                **({"ovr": "В MEGA_players.csv нет числового playerBestOvr для этого rosterId."} if ovr is None else {}),
                **({"offensePerGame": "Нет gamesPlayed в атакующих стат-строках."} if off_per_game is None else {}),
                **({"defensePerGame": "Нет gamesPlayed в защитной стат-строке."} if def_per_game is None else {}),
            },
        })

    max_games = max(team_games.values(), default=0) or 1
    # Award indexes are medians within the exact position among eligible players.
    offense_rows = [row for row in rows if row["eligible"] and row["position"] in OFFENSE_POSITIONS and row["offensePerGame"] is not None and row["offensePerGame"] > 0]
    defense_rows = [row for row in rows if row["eligible"] and row["defensePerGame"] is not None and row["defensePerGame"] > 0]
    _median_index(offense_rows, "offensePerGame", "position")
    _median_index(defense_rows, "defensePerGame", "position")
    for row in rows:
        row["offenseIndex"] = row.get("offenseIndex")
        row["defenseIndex"] = row.get("defenseIndex")
        total = weekly_points.get(row["id"], 0)
        row["mvpIndex"] = (round(.7*total/max_games + .3*total/row["sampleGames"], 2)
                           if row["eligible"] and total and row["sampleGames"] else None)
        row["mvpBasis"] = "атака" if row["offenseIndex"] is not None and row["offenseIndex"] >= (row["defenseIndex"] or -1) else "защита"
        if row["offenseIndex"] is None:
            row["nullReasons"]["offenseIndex"] = "Недостаточно участия или нет положительных атакующих баллов."
        if row["defenseIndex"] is None:
            row["nullReasons"]["defenseIndex"] = "Недостаточно участия или нет положительных защитных баллов."
        if row["mvpIndex"] is None:
            row["nullReasons"]["mvpIndex"] = "Игрок не прошёл порог участия или у него нет подходящих статистических баллов."

    races = {
        "mvp": _ranked(rows, "mvpIndex"),
        "opoy": _ranked(offense_rows, "offenseIndex"),
        "dpoy": _ranked(defense_rows, "defenseIndex"),
        "oroy": _ranked([row for row in offense_rows if row["rookie"]], "offenseIndex"),
        "droy": _ranked([row for row in defense_rows if row["rookie"]], "defenseIndex"),
    }

    position_leaders: list[dict[str, Any]] = []
    position_cohorts: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in offense_rows:
        position_cohorts[row["position"]].append({**row, "discipline": "Атака", "positionIndex": row["offenseIndex"], "scorePerGame": row["offensePerGame"]})
    for row in defense_rows:
        position_cohorts[row["position"]].append({**row, "discipline": "Защита", "positionIndex": row["defenseIndex"], "scorePerGame": row["defensePerGame"]})
    for discipline, position in sorted({(r["discipline"], r["position"]) for group in position_cohorts.values() for r in group}):
        members = [r for r in position_cohorts[position] if r["discipline"] == discipline]
        for leader in _ranked(members, "positionIndex", limit=3):
            position_leaders.append({
                "id": f"{discipline}:{position}:{leader['id']}", "discipline": discipline,
                "position": position, "rank": leader["rank"], "playerId": leader["id"],
                "player": leader["name"], "team": leader["team"], "ovr": leader["ovr"],
                "scorePerGame": leader["scorePerGame"], "positionIndex": leader["positionIndex"],
                "sampleGames": leader["sampleGames"], "rookie": leader["rookie"],
            })

    dependencies = _team_dependency(raw_stats, team_games)
    lower_ovr_high_output = [
        {**row, "awardIndex": max((value for value in (row["offenseIndex"], row["defenseIndex"]) if value is not None), default=None)}
        for row in rows
        if row["eligible"] and row["ovr"] is not None and row["ovr"] <= 75
        and max((value for value in (row["offenseIndex"], row["defenseIndex"]) if value is not None), default=0) >= 125
    ]
    lower_ovr_high_output.sort(key=lambda row: (-row["awardIndex"], -row["sampleGames"], row["name"].casefold()))

    source_files = ["docs/data/import_metadata.json", "MEGA_games.csv", "MEGA_players.csv", *STAT_FILES.values()]
    sources = []
    for filename in source_files:
        path = root / filename
        count = None
        if filename != "docs/data/import_metadata.json":
            if filename in STAT_FILES.values():
                count = len(_load_stat_rows(root, filename))
            else:
                count = len(load_csv(path))
        sources.append(_source(path, root, count))
    performance_manifest = root / "output/performance/manifest.json"
    performance_manifest_data = {}
    if performance_manifest.exists():
        perf_data = json.loads(performance_manifest.read_text(encoding="utf-8"))
        performance_manifest_data = perf_data
        sources.append({"path": "output/performance/manifest.json", "sha256": _digest(performance_manifest),
                        "snapshotId": context.snapshot_id, "excludedGames": perf_data.get("excludedGames", 0)})
    cache_missing = bool(performance_manifest_data) and not (root / ".cache/performance/inputs/MEGA_passing.csv").is_file()
    performance_mode = "validated-adjusted-cache" if not cache_missing else "verified-source-totals-no-adjustments"

    limitations = [
        "Рейтинги наград — экспериментальные: используются простые прозрачные баллы и медиана по позиции, а не утверждённая модель ценности игрока.",
        "Статистика накопительная и неполная: неделя 4 сыграна частично; сравнение по среднему за матч остаётся чувствительным к малой выборке.",
        "OVR — текущий playerBestOvr из MEGA_players.csv; исторический OVR на дату матча в этих данных отсутствует.",
        "Новичок определяется rookieYear == календарному году снимка; при пустом rookieYear используется yearsPro == 0.",
        "Доли зависимости описывают объём накопленной статистики, а не качество игроков или влияние на победу.",
    ]
    if not multi_team_count:
        limitations.append("В этом снимке среди игроков со статистикой нет нескольких строк по разным командам; агрегация всё равно сохраняет устойчивый rosterId и объединяет переходы между командами.")
    if no_ovr_count:
        limitations.append(f"Для {no_ovr_count} игроков не найден текущий OVR; они остаются в статистике, но не попадают в сравнение с OVR.")
    if cache_missing:
        limitations.append("В этом worktree не материализован кэш скорректированных стат-файлов. Использованы проверенные исходные сезонные итоги, поскольку performance manifest подтверждает 0 Force Win-исключений и отсутствие trade-коррекций.")

    return {
        "feature": "players", "schemaVersion": 1, "snapshotId": context.snapshot_id,
        "seasonIndex": context.csv_season_index, "weekIndex": context.export_week_index,
        "seasonNumber": context.display_season, "calendarYear": context.calendar_year,
        "period": {"edition": context.edition, "season": context.display_season, "weekIndex": context.export_week_index,
                   "weekNumber": context.export_week_index + 1, "completedThroughWeek": context.completed_through_week,
                   "weekProgress": week_progress, "regularSeasonGames": total_games},
        "sources": sources, "limitations": limitations, "rows": sorted(rows, key=lambda row: (row["name"].casefold(), row["id"])),
        "races": races, "positionLeaders": position_leaders, "teamDependence": dependencies,
        "lowOvrHighProduction": lower_ovr_high_output,
        "summary": {"playerRows": len(rows), "rookiesWithStats": rookie_count, "multiTeamPlayers": multi_team_count,
                    "playersWithoutOvr": no_ovr_count, "positionSources": dict(position_sources),
                    "teamCount": len(team_games), "gamesExcludedAsForceWin": force_win_games,
                    "performanceMode": performance_mode},
        "method": {
            "participation": "Для каждой команды берётся максимум gamesPlayed по стат-категориям, затем требуется не менее двух игр и не менее 50% доступных команде матчей. Если у команды была одна игра, порог равен одной.",
            "offenseScore": "QB: пасовые ярды + 20×пасовые TD − 35×INT − 5×sacks + выносные ярды + 20×выносные TD − 25×fumbles. HB/RB/FB: выносные ярды + 20×выносные TD − 25×fumbles + ярды на приёме + 20×приёмные TD + 5×приёмы. WR/TE: ярды на приёме + 20×приёмные TD + 5×приёмы + выносные ярды + 20×выносные TD − 25×fumbles.",
            "defenseScore": "10×tackles + 25×sacks + 30×INT + 15×forced fumbles + 12×fumble recoveries + 40×defensive TD.",
            "positionIndex": "Баллы за матч / медиана баллов за матч своей точной позиции × 100. Значение 100 равно медиане; 125 — на 25% выше неё. Для MVP отдельно учитываются оценки матчей. 70% — сумма, делённая на максимум игр клуба в лиге, 30% — средняя оценка за игру игрока.",
            "yardageAndTouchdowns": "В общей доле ярдов атаки учитываются пасовые ярды QB и выносные ярды. Receiving yards показаны отдельно, потому что они уже входят в пасовые ярды. Для TD аналогично: pass TD QB + rush TD; receiving TD показаны отдельно.",
            "lowOvrThreshold": "Низкий OVR: не выше 75. Высокий результат: индекс не ниже 125 при выполнении порога участия. Это визуальная экспериментальная отсечка.",
        },
    }

"""Build a local report of team and confirmed GM head-to-head history."""

from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

from mega.experiments import ASSET_DIR
from mega.inputs.cycle import CycleContext, canonical_input_sha256
from mega.inputs.games import COMPLETED_STATUSES, flag, is_current_game


ARCHIVE_RELATIVE = Path("archive/madden-27/season-1-regular-season")
ARCHIVE_FILES = ("games.csv", "MEGA_users.csv")
CLOSE_MARGIN = 7


def _read_csv(path: Path) -> list[dict[str, str]]:
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            return list(csv.DictReader(handle, strict=True))
    except (OSError, csv.Error, UnicodeDecodeError) as exc:
        raise ValueError(f"Не удалось прочитать CSV {path}: {exc}") from exc


def _load_team_assets() -> list[dict[str, Any]]:
    try:
        catalog = json.loads((ASSET_DIR / "teams.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Не удалось прочитать локальный каталог эмблем: {exc}") from exc
    result = []
    for team in catalog:
        code = str(team.get("code", "")).strip().lower()
        if not code:
            raise ValueError("В каталоге эмблем есть команда без кода")
        image_path = ASSET_DIR / "teams" / f"{code}.png"
        try:
            image = base64.b64encode(image_path.read_bytes()).decode("ascii")
        except OSError as exc:
            raise ValueError(f"Нет локальной эмблемы для {team.get('code')}: {image_path}") from exc
        result.append({
            "code": str(team["code"]),
            "slug": code,
            "names": [str(name) for name in team.get("names", [])],
            "primary": str(team.get("primary", "#171610")),
            "secondary": str(team.get("secondary", "#c91b23")),
            "image": f"data:image/png;base64,{image}",
        })
    if len(result) != 32:
        raise ValueError(f"Каталог эмблем должен содержать 32 команды, найдено {len(result)}")
    return result


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _required_int(row: dict[str, str], key: str, where: str) -> int:
    try:
        return int(str(row.get(key, "")).strip())
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{where}: поле {key} должно быть целым числом") from exc


def _source_week_users(rows: list[dict[str, str]], source: str) -> tuple[int, dict[str, dict[str, str]]]:
    if not rows:
        raise ValueError(f"Карта GM пуста: {source}")
    weeks = {_required_int(row, "sourceWeek", source) for row in rows}
    if len(weeks) != 1:
        raise ValueError(f"В карте GM смешаны недели источника: {source}")
    by_team: dict[str, dict[str, str]] = {}
    handles: dict[str, str] = {}
    for row in rows:
        team = (row.get("Team") or "").strip()
        gm = (row.get("GM") or "").strip()
        username = (row.get("neonsportzUserName") or "").strip()
        key = username.casefold()
        if not team or not gm:
            raise ValueError(f"В карте GM есть неполная запись: {source}")
        if team in by_team or (key and key in handles):
            raise ValueError(f"В карте GM повторяется команда или пользователь: {source}")
        by_team[team] = {"name": gm, "username": username}
        handles[key] = gm
    return next(iter(weeks)), by_team


def _load_inputs(root: Path) -> tuple[CycleContext, list[dict[str, Any]], list[dict[str, str]], list[dict[str, str]], list[dict[str, Any]]]:
    metadata_path = root / "docs/data/import_metadata.json"
    context = CycleContext.from_file(metadata_path, root)
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))

    current_games = _read_csv(root / "MEGA_games.csv")
    current_users = _read_csv(root / "MEGA_users.csv")
    current_source_week, current_gm_by_team = _source_week_users(current_users, "MEGA_users.csv")
    current_game_hash = canonical_input_sha256((root / "MEGA_games.csv").read_bytes())
    current_users_hash = canonical_input_sha256((root / "MEGA_users.csv").read_bytes())

    archive_root = root / ARCHIVE_RELATIVE
    archive_manifest = json.loads((archive_root / "manifest.json").read_text(encoding="utf-8"))
    archive_metadata = json.loads((archive_root / "import_metadata.json").read_text(encoding="utf-8"))
    if archive_metadata.get("snapshotId") != archive_manifest.get("snapshotId"):
        raise ValueError("Архивный manifest и import_metadata указывают на разные снимки")
    if int(archive_metadata.get("seasonIndex", -1)) != 0:
        raise ValueError("Архивный снимок должен описывать seasonIndex=0")
    archived_hashes = {item.get("path"): item for item in archive_manifest.get("entries", [])}
    for name in ARCHIVE_FILES:
        path = archive_root / name
        expected = archived_hashes.get(name)
        if expected is None:
            raise ValueError(f"Архивный manifest не содержит {name}")
        actual = _sha256(path)
        if actual != expected.get("sha256") or path.stat().st_size != expected.get("bytes"):
            raise ValueError(f"Хеш или размер архивного файла не совпадает с manifest: {name}")
    archive_games = _read_csv(archive_root / "games.csv")
    archive_users = _read_csv(archive_root / "MEGA_users.csv")
    archive_source_week, archive_gm_by_team = _source_week_users(archive_users, "archive/MEGA_users.csv")

    team_rows = _read_csv(root / "MEGA_teams.csv")
    divisions: dict[str, str] = {}
    for row in team_rows:
        name = (row.get("displayName") or row.get("teamName") or "").strip()
        division = (row.get("divName") or row.get("divisionName") or "").strip()
        if name and division:
            divisions[name] = division

    archive_games_normalized: list[dict[str, Any]] = []
    for row in archive_games:
        archive_games_normalized.append(
            {
                "id": row.get("id", ""),
                "season_index": 0,
                "week_index": _required_int(row, "week", "archive/games.csv") - 1,
                "stage_index": 1,
                "home": (row.get("homeTeam") or "").strip(),
                "away": (row.get("awayTeam") or "").strip(),
                "home_score": _required_int(row, "homeScore", "archive/games.csv"),
                "away_score": _required_int(row, "awayScore", "archive/games.csv"),
                "force_win": flag(row.get("homeForceWin", "False")) or flag(row.get("awayForceWin", "False")),
                "gm_eligible": True,
                "source": "archive",
                "gm_by_team": archive_gm_by_team,
                "map_week": archive_source_week,
                "raw_week_base": 0,
            }
        )

    current_games_normalized: list[dict[str, Any]] = []
    for row in current_games:
        try:
            if int(row.get("seasonIndex", "-1")) != context.csv_season_index:
                continue
            if int(row.get("stageIndex", "-1")) != 1 or not is_current_game(row):
                continue
            if row.get("status", "").strip() not in COMPLETED_STATUSES:
                continue
            week_index = _required_int(row, "weekIndex", "MEGA_games.csv")
            if week_index > context.export_week_index:
                continue
            home, away = (row.get("homeTeam") or "").strip(), (row.get("awayTeam") or "").strip()
            home_score = _required_int(row, "homeScore", "MEGA_games.csv")
            away_score = _required_int(row, "awayScore", "MEGA_games.csv")
            gm_eligible = True
            if "home_is_user" in row and "away_is_user" in row:
                gm_eligible = flag(row.get("home_is_user", "False")) and flag(row.get("away_is_user", "False"))
            current_games_normalized.append(
                {
                    "id": row.get("id", ""),
                    "season_index": context.csv_season_index,
                    "week_index": week_index,
                    "stage_index": 1,
                    "home": home,
                    "away": away,
                    "home_score": home_score,
                    "away_score": away_score,
                    "force_win": flag(row.get("home_fw", "False")) or flag(row.get("away_fw", "False")),
                    "gm_eligible": gm_eligible,
                    "source": "current",
                    "gm_by_team": current_gm_by_team,
                    "map_week": current_source_week,
                    "raw_week_base": 0,
                }
            )
        except ValueError:
            # Invalid flags are input errors; unfinished rows are rejected above.
            raise

    normalized = archive_games_normalized + current_games_normalized
    included: list[dict[str, Any]] = []
    seen: set[tuple[int, int, str, str]] = set()
    for game in normalized:
        if not game["home"] or not game["away"] or game["home"] == game["away"]:
            raise ValueError(f"Некорректная пара команд в игре {game['id']}")
        if game["week_index"] < 0:
            raise ValueError(f"Некорректный номер недели в игре {game['id']}")
        # A Force Win is an official result, but not an analytical game.
        if game["force_win"]:
            continue
        key = (game["season_index"], game["week_index"], *sorted((game["home"], game["away"])))
        if key in seen:
            raise ValueError(f"После фильтрации замен остались зеркальные дубли: {key}")
        seen.add(key)
        game["postseason"] = game["week_index"] >= 18
        game["division_game"] = bool(divisions.get(game["home"])) and divisions.get(game["home"]) == divisions.get(game["away"])
        game["division"] = divisions.get(game["home"]) if game["division_game"] else ""
        included.append(game)

    sources = [
        {
            "seasonIndex": 0,
            "seasonNumber": 1,
            "snapshotId": archive_manifest["snapshotId"],
            "capturedDate": archive_manifest.get("capturedDate"),
            "files": [
                {"path": (ARCHIVE_RELATIVE / "games.csv").as_posix(), "sha256": archived_hashes["games.csv"]["sha256"]},
                {"path": (ARCHIVE_RELATIVE / "MEGA_users.csv").as_posix(), "sha256": archived_hashes["MEGA_users.csv"]["sha256"]},
            ],
            "gmMapSourceWeek": archive_source_week,
        },
        {
            "seasonIndex": context.csv_season_index,
            "seasonNumber": context.display_season,
            "snapshotId": context.snapshot_id,
            "files": [
                {"path": "MEGA_games.csv", "sha256": current_game_hash},
                {"path": "MEGA_users.csv", "sha256": current_users_hash},
                {
                    "path": "MEGA_teams.csv",
                    "sha256": next(
                        item.get("canonicalSha256") or item.get("workingSha256")
                        for item in metadata["inputs"] if item.get("path") == "MEGA_teams.csv"
                    ),
                },
            ],
            "gmMapSourceWeek": current_source_week,
        },
    ]
    return context, included, team_rows, current_users, sources


def _result_for(entity_a: str, game: dict[str, Any]) -> tuple[str, int, int]:
    if game["home_entity"] == entity_a:
        a_score, b_score = game["home_score"], game["away_score"]
    else:
        a_score, b_score = game["away_score"], game["home_score"]
    outcome = "W" if a_score > b_score else "L" if a_score < b_score else "T"
    return outcome, a_score, b_score


def _aggregate(entity_a: str, entity_b: str, games: list[dict[str, Any]], *, name_a: str, name_b: str) -> dict[str, Any]:
    ordered = sorted(games, key=lambda g: (g["season_index"], g["week_index"], g["stage_index"], str(g["id"])))
    wins = losses = ties = points_for = points_against = close_wins = close_losses = close_ties = 0
    current_kind, current_count = "", 0
    longest_a = longest_b = 0
    run_kind, run_count = "", 0
    largest_win: dict[str, Any] | None = None
    by_season: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for game in ordered:
        game["home_entity"] = game["home_entity"]
        game["away_entity"] = game["away_entity"]
        outcome, score_a, score_b = _result_for(entity_a, game)
        margin = score_a - score_b
        points_for += score_a
        points_against += score_b
        if outcome == "W":
            wins += 1
        elif outcome == "L":
            losses += 1
        else:
            ties += 1
        if abs(margin) <= CLOSE_MARGIN:
            if outcome == "W":
                close_wins += 1
            elif outcome == "L":
                close_losses += 1
            else:
                close_ties += 1
        if outcome == run_kind:
            run_count += 1
        else:
            run_kind, run_count = outcome, 1
        if run_kind == "W":
            longest_a = max(longest_a, run_count)
        elif run_kind == "L":
            longest_b = max(longest_b, run_count)
        by_season[game["season_index"]].append(game)
        winner = name_a if outcome == "W" else name_b if outcome == "L" else None
        if winner and (largest_win is None or abs(margin) > largest_win["margin"]):
            largest_win = {
                "winner": winner,
                "loser": name_b if outcome == "W" else name_a,
                "margin": abs(margin),
                "winnerScore": max(score_a, score_b),
                "loserScore": min(score_a, score_b),
                "seasonIndex": game["season_index"],
                "weekIndex": game["week_index"],
                "playoff": game["postseason"],
            }
    if ordered:
        last_outcome, _, _ = _result_for(entity_a, ordered[-1])
        current_kind = last_outcome
        current_count = 0
        for game in reversed(ordered):
            outcome, _, _ = _result_for(entity_a, game)
            if outcome != current_kind:
                break
            current_count += 1
    else:
        current_kind, current_count = "", 0

    def summary(selected: list[dict[str, Any]]) -> dict[str, Any]:
        w = l = t = pf = pa = 0
        close_w = close_l = close_t = 0
        outcomes = []
        summary_largest: dict[str, Any] | None = None
        for game in selected:
            result, a_score, b_score = _result_for(entity_a, game)
            outcomes.append(result)
            pf += a_score
            pa += b_score
            if result == "W":
                w += 1
            elif result == "L":
                l += 1
            else:
                t += 1
            if abs(a_score - b_score) <= CLOSE_MARGIN:
                if result == "W":
                    close_w += 1
                elif result == "L":
                    close_l += 1
                else:
                    close_t += 1
            if result in {"W", "L"}:
                margin = abs(a_score - b_score)
                if summary_largest is None or margin > summary_largest["margin"]:
                    summary_largest = {
                        "winner": name_a if result == "W" else name_b,
                        "loser": name_b if result == "W" else name_a,
                        "margin": margin,
                        "winnerScore": max(a_score, b_score),
                        "loserScore": min(a_score, b_score),
                    }
        streak_count = 0
        if outcomes:
            last_result = outcomes[-1]
            for result in reversed(outcomes):
                if result != last_result:
                    break
                streak_count += 1
        else:
            last_result = "—"
        return {
            "sampleSize": len(selected), "wins": w, "losses": l, "ties": t,
            "pointsFor": pf, "pointsAgainst": pa, "pointDiff": pf - pa,
            "averageMargin": round((pf - pa) / len(selected), 2) if selected else 0.0,
            "closeGames": close_w + close_l + close_t,
            "closeRecord": {"wins": close_w, "losses": close_l, "ties": close_t},
            "currentStreak": {"result": last_result, "count": streak_count},
            "largestWin": summary_largest or {"margin": None, "reason": "В выборке нет побед"},
        }

    timeline = []
    for game in ordered:
        outcome, score_a, score_b = _result_for(entity_a, game)
        timeline.append({
            "seasonIndex": game["season_index"],
            "seasonNumber": game["season_index"] + 1,
            "weekIndex": game["week_index"],
            "weekNumber": game["week_index"] + 1,
            "postseason": game["postseason"],
            "homeTeam": game["home"],
            "awayTeam": game["away"],
            "teamForA": game["home"] if game["home_entity"] == entity_a else game["away"],
            "teamForB": game["away"] if game["home_entity"] == entity_a else game["home"],
            "homeScore": game["home_score"],
            "awayScore": game["away_score"],
            "scoreA": score_a,
            "scoreB": score_b,
            "margin": score_a - score_b,
            "result": outcome,
        })
    regular = [g for g in ordered if not g["postseason"]]
    division = [g for g in regular if g["division_game"]]
    playoffs = [g for g in ordered if g["postseason"]]
    return {
        "sampleSize": len(ordered), "wins": wins, "losses": losses, "ties": ties,
        "pointsFor": points_for, "pointsAgainst": points_against,
        "pointDiff": points_for - points_against,
        "averageMargin": round((points_for - points_against) / len(ordered), 2) if ordered else 0.0,
        "closeGames": close_wins + close_losses + close_ties,
        "closeRecord": {"wins": close_wins, "losses": close_losses, "ties": close_ties},
        "currentStreak": {"result": current_kind or "—", "count": current_count},
        "longestWinStreakA": longest_a,
        "longestWinStreakB": longest_b,
        "largestWin": largest_win or {"margin": None, "reason": "В выборке нет побед"},
        "timeline": timeline,
        "regularSeason": summary(regular),
        "division": summary(division),
        "playoffs": summary(playoffs),
        "bySeason": {str(season): summary(items) for season, items in sorted(by_season.items())},
        "firstObserved": _period(ordered[0]) if ordered else None,
        "lastObserved": _period(ordered[-1]) if ordered else None,
    }


def _period(game: dict[str, Any]) -> dict[str, Any]:
    return {
        "seasonIndex": game["season_index"],
        "seasonNumber": game["season_index"] + 1,
        "weekIndex": game["week_index"],
        "weekNumber": game["week_index"] + 1,
        "playoff": game["postseason"],
    }


def _pair_rows(games: list[dict[str, Any]], divisions: dict[str, str]) -> list[dict[str, Any]]:
    groups: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for game in games:
        team_a, team_b = sorted((game["home"], game["away"]), key=str.casefold)
        game_copy = dict(game, home_entity=game["home"], away_entity=game["away"])
        groups[(team_a, team_b)].append(game_copy)
    rows = []
    for (team_a, team_b), all_games in sorted(groups.items(), key=lambda item: (item[0][0].casefold(), item[0][1].casefold())):
        for season_index, selected in [(None, all_games)] + sorted(
            (season, [g for g in all_games if g["season_index"] == season])
            for season in {g["season_index"] for g in all_games}
        ):
            if season_index is not None and not selected:
                continue
            name_a, name_b = team_a, team_b
            aggregate = _aggregate(team_a, team_b, selected, name_a=name_a, name_b=name_b)
            rows.append({
                "id": f"team:{'all' if season_index is None else season_index}:{team_a.casefold()}|{team_b.casefold()}",
                "type": "team_pair",
                "period": "all" if season_index is None else f"season_{season_index + 1}",
                "entityA": {"id": team_a.casefold(), "name": team_a},
                "entityB": {"id": team_b.casefold(), "name": team_b},
                "divisionName": divisions.get(team_a) if divisions.get(team_a) == divisions.get(team_b) else "",
                "teamMatchups": [f"{team_a} — {team_b}"],
                **aggregate,
            })
            if season_index is not None:
                rows[-1]["seasonIndex"] = season_index
    return rows


def _gm_pair_rows(games: list[dict[str, Any]]) -> list[dict[str, Any]]:
    groups: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    labels: dict[str, str] = {}
    matchup_names: dict[tuple[str, str], set[str]] = defaultdict(set)
    for game in games:
        if game["week_index"] != game["map_week"] or not game["gm_eligible"]:
            continue
        home_owner = game["gm_by_team"].get(game["home"])
        away_owner = game["gm_by_team"].get(game["away"])
        if not home_owner or not away_owner or not home_owner["username"] or not away_owner["username"]:
            continue
        home_id = home_owner["username"].casefold()
        away_id = away_owner["username"].casefold()
        if home_id == away_id:
            continue
        entity_a_id, entity_b_id = sorted((home_id, away_id))
        labels[home_id], labels[away_id] = home_owner["name"], away_owner["name"]
        copy = dict(game, home_entity=home_id, away_entity=away_id)
        groups[(entity_a_id, entity_b_id)].append(copy)
        matchup_names[(entity_a_id, entity_b_id)].add(f"{home_owner['name']} ({game['home']}) — {away_owner['name']} ({game['away']})")
    rows = []
    for (entity_a, entity_b), all_games in sorted(groups.items()):
        for season_index, selected in [(None, all_games)] + sorted(
            (season, [g for g in all_games if g["season_index"] == season])
            for season in {g["season_index"] for g in all_games}
        ):
            name_a, name_b = labels[entity_a], labels[entity_b]
            aggregate = _aggregate(entity_a, entity_b, selected, name_a=name_a, name_b=name_b)
            rows.append({
                "id": f"gm:{'all' if season_index is None else season_index}:{entity_a}|{entity_b}",
                "type": "gm_pair",
                "period": "all" if season_index is None else f"season_{season_index + 1}",
                "entityA": {"id": entity_a, "name": name_a},
                "entityB": {"id": entity_b, "name": name_b},
                "division": "",
                "teamMatchups": sorted(matchup_names[(entity_a, entity_b)]),
                **aggregate,
            })
            if season_index is not None:
                rows[-1]["seasonIndex"] = season_index
    return rows


def build_report(root: Path) -> dict[str, Any]:
    context, games, team_rows, _users, sources = _load_inputs(root)
    divisions = {}
    for row in team_rows:
        name = (row.get("displayName") or row.get("teamName") or "").strip()
        division = (row.get("divName") or row.get("divisionName") or "").strip()
        if name and division:
            divisions[name] = division
    team_rows_out = _pair_rows(games, divisions)
    gm_rows_out = _gm_pair_rows(games)
    if not team_rows_out:
        raise ValueError("Нет завершённых игр для отчёта личных встреч")
    active_games = [g for g in games if g["season_index"] == context.csv_season_index]
    limitations = [
        "Force Win матчи исключены из аналитического баланса обеих команд.",
        f"Близкая игра в отчёте — разница не более {CLOSE_MARGIN} очков включительно.",
        "Историческая карта GM подтверждает состав только на sourceWeek; пары GM показаны лишь для игр этой недели. Для текущих игр также требуются флаги, что обе стороны были пользовательскими командами.",
        "Архив сезона 1 содержит регулярные матчи; исторические игры плей-офф из него недоступны. Плей-офф сезона 2 появится при наличии завершённых матчей в текущем снимке.",
        "Даты матчей не входят в используемый экспорт; порядок серий задан сезоном, стадией и индексом недели.",
    ]
    return {
        "feature": "rivals",
        "schemaVersion": 1,
        "snapshotId": context.snapshot_id,
        "seasonIndex": context.csv_season_index,
        "weekIndex": context.export_week_index,
        "seasonNumber": context.display_season,
        "completedThroughWeek": context.completed_through_week,
        "sources": sources,
        "limitations": limitations,
        "summary": {
            "includedGames": len(games),
            "activeSeasonGames": len(active_games),
            "teamPairRows": len(team_rows_out),
            "confirmedGmPairRows": len(gm_rows_out),
            "teamPairCount": sum(row["period"] == "all" for row in team_rows_out),
            "gmPairCount": sum(row["period"] == "all" for row in gm_rows_out),
            "closeMargin": CLOSE_MARGIN,
        },
        "rows": team_rows_out + gm_rows_out,
    }


def _embedded_json(report: dict[str, Any]) -> str:
    return json.dumps(report, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")


def render_html(report: dict[str, Any]) -> str:
    report_data = _embedded_json(report)
    team_data = _embedded_json(_load_team_assets())
    template = r"""<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light">
  <title>MEGA · Личные встречи</title>
  <style>
    :root {
      color-scheme: light;
      --paper:#faf6ec;
      --ink:#171610;
      --muted:#625e54;
      --soft:#dfd8c9;
      --red:#c91b23;
      --blue:#cfe8f4;
      --blue-ink:#155f8b;
      --bad:#f2d1d0;
      --bad-ink:#a8151c;
      --neutral:#e7e2d7;
      --max:1480px;
      font-family:Arial,sans-serif;
      font-synthesis:none;
      text-rendering:optimizeLegibility;
    }
    *{box-sizing:border-box}
    html{background:var(--paper);scroll-behavior:smooth}
    body{position:relative;max-width:1600px;min-width:320px;margin:0 auto;padding:0 3.2vw;background:var(--paper);color:var(--ink);font:16px/1.45 Arial,sans-serif}
    body:after{position:fixed;z-index:10;inset:0;pointer-events:none;content:"";opacity:.065;background-image:url("data:image/svg+xml,%3Csvg viewBox='0 0 160 160' xmlns='http://www.w3.org/2000/svg' width='160' height='160'%3E%3Cfilter id='grain'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.82' numOctaves='3' stitchTiles='stitch'/%3E%3C/filter%3E%3Cpath fill='%23000' filter='url(%23grain)' d='M0 0h160v160H0z'/%3E%3C/svg%3E");mix-blend-mode:multiply}
    a{color:inherit;text-decoration:none}
    button,input,select{font:inherit}
    button,select{cursor:pointer}
    :focus-visible{outline:3px solid #126d9a;outline-offset:3px}
    .black{font-family:"Arial Black",Arial,sans-serif;font-weight:1000;letter-spacing:-.065em}
    .masthead{display:flex;align-items:center;gap:clamp(20px,4vw,70px);min-height:84px;border-bottom:5px solid var(--red);padding:10px 0}
    .brand{flex:0 0 auto;font:1000 clamp(40px,5.4vw,76px)/.9 "Arial Black",Arial,sans-serif;letter-spacing:-.1em}
    .nav{display:flex;align-items:center;gap:clamp(13px,3vw,42px);margin-right:auto;font-size:clamp(13px,1.3vw,19px);font-weight:800}
    .nav-current{display:inline-block;padding:7px 12px;background:var(--red);color:white;transform:skew(-5deg)}
    .nav-current span{display:inline-block;transform:skew(5deg)}
    .snapshot{flex:0 0 auto;text-align:right;font-size:12px;font-weight:800;line-height:1.55}
    .snapshot small{display:block;color:var(--muted);font-size:10px;font-weight:700}
    .strip{display:flex;justify-content:space-between;gap:14px;padding:10px 0;border-bottom:1px solid var(--ink);font-size:12px;font-weight:800}
    .strip .prelim{color:var(--red)}
    main{padding-bottom:30px}
    .lead{margin:22px 0 8px}
    .rubric{display:inline-block;padding:5px 12px;background:var(--red);color:#fff;font:italic 1000 13px "Arial Black",Arial,sans-serif;letter-spacing:.03em;transform:skew(-5deg)}
    .rubric span{display:inline-block;transform:skew(5deg)}
    .lead h1{max-width:1150px;margin:11px 0 3px;font-size:clamp(38px,5.6vw,78px);line-height:.96;letter-spacing:-.085em}
    .lead p{margin:8px 0 0;color:#464238;font-size:clamp(15px,1.6vw,22px)}
    .hero-grid{display:grid;grid-template-columns:minmax(0,1.06fr) minmax(0,.94fr);gap:clamp(22px,3vw,46px);margin-top:20px;padding:0 0 22px;border-bottom:2px solid var(--ink)}
    .feature{min-width:0}
    .feature-top{display:flex;justify-content:space-between;align-items:center;gap:12px;margin-bottom:12px;padding:8px 0;border-top:3px solid var(--red);border-bottom:1px solid var(--soft);font-size:11px;font-weight:900;letter-spacing:.07em;text-transform:uppercase}
    .feature-top .feature-period{color:var(--muted);font-size:10px;text-align:right}
    .faceoff{display:grid;grid-template-columns:minmax(0,1fr) auto minmax(0,1fr);align-items:center;gap:clamp(8px,1.2vw,18px);padding:5px 0 10px}
    .face-side{display:flex;min-width:0;align-items:center;gap:12px}
    .face-side.right{flex-direction:row-reverse;text-align:right}
    .face-side .team-mark{width:clamp(56px,6.6vw,91px);height:clamp(56px,6.6vw,91px);padding:7px;border-radius:50%;background:#fff;box-shadow:0 0 0 1px var(--soft)}
    .face-name{display:block;font:1000 clamp(18px,2.4vw,34px)/.98 "Arial Black",Arial,sans-serif;letter-spacing:-.065em}
    .face-record{display:block;margin-top:5px;color:var(--muted);font-size:11px;font-weight:800}
    .series-score{white-space:nowrap;font:1000 clamp(48px,7vw,98px)/.9 "Arial Black",Arial,sans-serif;letter-spacing:-.11em}
    .series-score i{padding:0 .06em;color:var(--red);font-style:normal}
    .series-meta{display:flex;flex-wrap:wrap;gap:8px 18px;margin:4px 0 14px;padding:10px 0;border-top:1px solid var(--soft);border-bottom:1px solid var(--soft);font-size:12px;font-weight:800}
    .series-meta strong{font:1000 20px "Arial Black",Arial,sans-serif}
    .series-meta .accent{color:var(--red)}
    .timeline{display:grid;gap:0}
    .timeline-title{margin:0 0 3px;font-size:11px;font-weight:900;letter-spacing:.08em;text-transform:uppercase}
    .game-line{display:grid;grid-template-columns:78px minmax(0,1fr);align-items:center;gap:12px;padding:8px 0;border-bottom:1px solid var(--soft)}
    .game-period{color:var(--muted);font-size:10px;font-weight:800}
    .game-result{display:flex;align-items:center;gap:8px;min-width:0;font-size:12px;font-weight:800}
    .game-result .game-team{display:flex;align-items:center;gap:5px;min-width:0}
    .game-result .game-team:last-child{flex-direction:row-reverse}
    .game-result .game-score{white-space:nowrap;font:1000 18px "Arial Black",Arial,sans-serif;letter-spacing:-.05em}
    .team-mark{display:inline-grid;flex:0 0 auto;place-items:center;overflow:hidden;padding:4px;border:1px solid #d5cfbf;border-radius:4px;background:#fff}
    .team-mark img{display:block;width:100%;height:100%;object-fit:contain}
    .team-mark.small{width:30px;height:30px;padding:3px}
    .team-mark.medium{width:40px;height:40px;padding:4px}
    .trend{min-width:0;border-left:1px solid var(--soft);padding-left:clamp(15px,2.1vw,30px)}
    .section-label{display:flex;justify-content:space-between;align-items:baseline;gap:10px;margin-bottom:8px;padding-top:8px;border-top:3px solid var(--red);font-weight:900}
    .section-label h2{margin:0;font:1000 clamp(19px,2vw,27px)/1.1 "Arial Black",Arial,sans-serif;letter-spacing:-.06em}
    .section-label small{color:var(--muted);font-size:10px;font-weight:700;text-align:right}
    .trend-note{margin:-1px 0 4px;color:var(--muted);font-size:11px}
    .trend-svg{display:block;width:100%;height:auto;overflow:visible}
    .trend-svg text{fill:var(--ink);font-family:Arial,sans-serif}
    .trend-svg .gridline{stroke:#d9d2c4;stroke-width:1}
    .trend-svg .baseline{stroke:#777164;stroke-width:1.5;stroke-dasharray:6 6}
    .trend-svg .trendline{fill:none;stroke:#171610;stroke-width:3}
    .trend-svg .point-square{stroke:#171610;stroke-width:1.4}
    .legend{display:flex;flex-wrap:wrap;gap:9px 16px;margin:5px 0 0;font-size:10px;font-weight:800}
    .legend span{display:inline-flex;align-items:center;gap:6px}
    .legend i{width:12px;height:12px;border:1px solid #8a8377;border-radius:2px}
    .legend .adv{background:var(--blue)}.legend .disadv{background:var(--bad)}
    .chart-foot{margin:7px 0 0;color:var(--muted);font-size:10px}
    .filters{display:grid;grid-template-columns:minmax(170px,1.15fr) minmax(140px,.7fr) minmax(160px,.8fr) auto;align-items:end;gap:13px;margin:22px 0 18px;padding:12px 0 14px;border-top:3px solid var(--red);border-bottom:1px solid var(--ink)}
    .control{display:grid;gap:5px;min-width:0}
    .control label,.control>span{font-size:10px;font-weight:900;letter-spacing:.08em;text-transform:uppercase}
    .control input,.control select{width:100%;min-height:39px;padding:7px 9px;border:1px solid #a9a293;border-radius:0;background:transparent;color:var(--ink)}
    .control input::placeholder{color:#817c71}
    .tabs{display:flex;gap:5px}
    .tabs button{min-height:39px;padding:7px 10px;border:1px solid var(--ink);border-radius:0;background:transparent;color:var(--ink);font-size:11px;font-weight:900}
    .tabs button[aria-pressed=true]{border-color:var(--red);background:var(--red);color:#fff}
    .results-head{display:flex;justify-content:space-between;align-items:baseline;gap:12px;margin:0 0 2px}
    .results-head h2{margin:0;font:1000 clamp(21px,2.5vw,32px) "Arial Black",Arial,sans-serif;letter-spacing:-.06em}
    .results-count{color:var(--muted);font-size:11px;font-weight:800}
    .result-list{border-top:2px solid var(--ink)}
    .result-row{display:grid;width:100%;grid-template-columns:minmax(250px,1.3fr) repeat(3,minmax(95px,.55fr)) minmax(118px,.7fr) 24px;align-items:center;gap:11px;padding:10px 4px;border:0;border-bottom:1px solid #cfc8ba;border-radius:0;background:transparent;color:var(--ink);text-align:left}
    .result-row:hover,.result-row[aria-pressed=true]{background:#f0eadd}
    .result-names{display:flex;align-items:center;gap:8px;min-width:0}
    .result-name-block{min-width:0}
    .result-name{display:block;overflow:hidden;font:1000 16px/1.05 "Arial Black",Arial,sans-serif;letter-spacing:-.045em;text-overflow:ellipsis;white-space:nowrap}
    .result-sub{display:block;overflow:hidden;margin-top:3px;color:var(--muted);font-size:10px;text-overflow:ellipsis;white-space:nowrap}
    .result-value{display:block;font:1000 17px/1.05 "Arial Black",Arial,sans-serif;letter-spacing:-.04em;font-variant-numeric:tabular-nums}
    .result-label{display:block;margin-top:3px;color:var(--muted);font-size:9px;font-weight:800}
    .advantage{color:var(--blue-ink)}.disadvantage{color:var(--bad-ink)}.balanced{color:#625e54}
    .row-arrow{color:var(--red);font:1000 24px Arial;text-align:right}
    .empty{padding:25px 0;border-bottom:1px solid var(--ink);font-weight:800}
    .method{display:grid;grid-template-columns:1fr 1fr;gap:26px;margin:40px 0 12px;padding-top:12px;border-top:3px solid var(--red)}
    .method h2{margin:0 0 10px;font:1000 22px "Arial Black",Arial,sans-serif;letter-spacing:-.06em}
    .method p,.method li{font-size:12px}
    .method p{margin:6px 0;color:#49453d}
    .method ul{margin:8px 0;padding-left:19px}
    .method li{margin:5px 0}
    .source-line{display:grid;grid-template-columns:1fr 1fr;gap:18px;margin-top:18px;padding:12px 0;border-top:1px solid var(--ink);font-size:10px;line-height:1.4}
    .source-line strong{font-family:"Arial Black",Arial,sans-serif}
    footer{display:flex;justify-content:space-between;gap:12px;padding:12px 0 22px;border-top:2px solid var(--ink);font-size:11px;font-weight:800}
    .skip{position:absolute;left:-9999px}.skip:focus{z-index:20;left:8px;top:8px;padding:9px;background:var(--paper);border:2px solid var(--red)}
    .sr-only{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}
    @media(max-width:900px){
      .masthead{gap:20px}.snapshot{font-size:10px}.hero-grid{grid-template-columns:1fr 1fr;gap:18px}.result-row{grid-template-columns:minmax(210px,1.2fr) repeat(3,minmax(72px,.48fr)) minmax(95px,.65fr) 20px;gap:7px}.result-value{font-size:15px}
    }
    @media(max-width:650px){
      body{padding:0 4vw;font-size:14px}
      .masthead{flex-wrap:wrap;gap:7px 14px;padding:10px 0}
      .brand{font-size:47px}
      .nav{order:3;width:100%;justify-content:flex-start;gap:10px;font-size:13px}
      .snapshot{margin-left:auto;font-size:10px}
      .strip{font-size:10px}
      .lead{margin-top:15px}.lead h1{font-size:10vw;line-height:.95}.lead p{font-size:14px}
      .hero-grid{grid-template-columns:1fr;gap:18px;margin-top:14px}
      .trend{border-left:0;border-top:1px solid var(--ink);padding:14px 0 0}
      .faceoff{gap:5px}
      .face-side{flex-direction:column;justify-content:center;gap:4px;text-align:center}
      .face-side.right{flex-direction:column;text-align:center}
      .face-side .team-mark{width:64px;height:64px;padding:5px}
      .face-name{font-size:clamp(17px,5vw,23px)}
      .face-record{font-size:9px}
      .series-score{font-size:17vw}
      .series-meta{font-size:10px}
      .game-line{grid-template-columns:65px minmax(0,1fr);gap:7px}
      .game-result{gap:5px;font-size:10px}
      .game-result .game-team{gap:3px}
      .game-result .team-mark{width:25px;height:25px;padding:2px}
      .game-result .game-score{font-size:16px}
      .section-label h2{font-size:21px}
      .trend-note{font-size:10px}
      .legend{font-size:9px}
      .filters{grid-template-columns:1fr 1fr;gap:9px;margin:18px 0 14px}
      .control.search{grid-column:1/-1}
      .tabs{grid-column:1/-1}
      .tabs button{flex:1}
      .result-row{grid-template-columns:minmax(0,1fr) auto;gap:5px 10px;padding:10px 2px}
      .result-names{grid-column:1;grid-row:1/3}
      .result-row .record-cell{grid-column:2;grid-row:1;text-align:right}
      .result-row .margin-cell{grid-column:2;grid-row:2;text-align:right}
      .result-row .close-cell{display:none}
      .result-row .latest-cell{display:none}
      .result-row .row-arrow{display:none}
      .result-name{font-size:15px}
      .result-sub{font-size:9px}
      .result-value{font-size:15px}
      .method{grid-template-columns:1fr;gap:12px;margin-top:28px}
      .method h2{font-size:20px}
      .source-line{grid-template-columns:1fr;gap:8px}
      footer{font-size:10px}
    }
    @media(max-width:370px){
      .face-side .team-mark{width:56px;height:56px}
      .series-score{font-size:16vw}
      .series-meta{gap:5px 10px}
      .game-line{grid-template-columns:58px minmax(0,1fr)}
      .game-result .team-label{max-width:55px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
      .filters{grid-template-columns:1fr}
      .control.search,.tabs{grid-column:1}
    }
  </style>
</head>
<body>
<a class="skip" href="#results">Перейти к списку встреч</a>
<header class="masthead">
  <a class="brand" href="#" aria-label="MEGA">MEGA</a>
  <nav class="nav" aria-label="Раздел">
    <span class="nav-current"><span>Личные встречи</span></span>
  </nav>
  <div class="snapshot" id="snapshot"></div>
</header>
<div class="strip">
  <span id="cycle-strip"></span>
  <span class="prelim">История по доступным данным</span>
</div>
<main>
  <section class="lead" aria-labelledby="page-title">
    <div class="rubric"><span>Соперничества</span></div>
    <h1 class="black" id="page-title">Личные встречи</h1>
    <p id="lead-summary"></p>
  </section>
  <section class="hero-grid" id="featured" aria-label="Главное соперничество и график">
    <article class="feature">
      <div class="feature-top"><span id="feature-kicker">Серия пары</span><span class="feature-period" id="feature-period"></span></div>
      <h2 class="sr-only" id="feature-title"></h2>
      <div class="faceoff" id="faceoff"></div>
      <div class="series-meta" id="series-meta"></div>
      <div class="timeline" id="timeline" aria-label="Лента встреч"></div>
    </article>
    <section class="trend" aria-labelledby="trend-title">
      <div class="section-label"><h2 id="trend-title">Разница в каждой встрече</h2><small id="trend-pair"></small></div>
      <p class="trend-note">Линия 0 означает равный счёт. Цвет показывает, чья сторона пары набрала больше очков.</p>
      <div id="trend-chart"></div>
      <div class="legend"><span><i class="adv"></i>преимущество команды A</span><span><i class="disadv"></i>преимущество команды B</span></div>
      <p class="chart-foot">Порядок точек: сезон, неделя и стадия. Это история встреч, не прогноз.</p>
    </section>
  </section>
  <section aria-labelledby="results-heading">
    <div class="filters" id="filters" aria-label="Фильтры отчёта">
      <div class="control search"><label for="search">Найти команду или GM</label><input id="search" type="search" placeholder="Например, Chiefs" autocomplete="off"></div>
      <div class="control"><label for="period-filter">Период</label><select id="period-filter"><option value="all">Все сезоны</option></select></div>
      <div class="control"><label for="scope-filter">Срез</label><select id="scope-filter"><option value="overall">Все игры</option><option value="regularSeason">Регулярный сезон</option><option value="division">Внутри дивизиона</option><option value="playoffs">Плей-офф</option></select></div>
      <div class="control"><span>Тип встреч</span><div class="tabs" role="group" aria-label="Тип встреч"><button id="teams-tab" type="button" aria-pressed="true">Команды</button><button id="gm-tab" type="button" aria-pressed="false">GM</button></div></div>
    </div>
    <div class="results-head"><h2 id="results-heading">История соперничеств</h2><span class="results-count" id="results-count" aria-live="polite"></span></div>
    <div id="results" class="result-list" aria-live="polite"></div>
  </section>
  <section class="method" aria-label="Методика и ограничения">
    <div>
      <div class="rubric"><span>Методика</span></div>
      <h2>Как читать баланс</h2>
      <p>Порядок команды A и B закреплён в ключе пары. W-L-T, очки за/против, разница и серия всегда показаны со стороны A. Самое крупное преимущество берётся из одной игры.</p>
      <p>Close game: разница не больше 7 очков включительно. Дивизион учитывает только команды одного дивизиона в регулярном сезоне. Плей-офф выведен отдельно. Force Win исключён для обеих команд.</p>
      <p>График показывает разницу очков по хронологии. Пастельно-синий маркер означает преимущество A; красный - преимущество B. Цвет не зависит от высоты точки.</p>
    </div>
    <div>
      <div class="rubric"><span>Границы данных</span></div>
      <h2>Источники и ограничения</h2>
      <ul id="limitations"></ul>
      <p>Эмблемы встроены из локального каталога пакета; страница не обращается к соседнему worktree или внешней сети.</p>
    </div>
  </section>
  <div class="source-line" id="sources"></div>
</main>
<footer><span>MEGA · Madden 27 · экспериментальная локальная версия</span><span id="footer-snapshot"></span></footer>
<script id="report-data" type="application/json">__REPORT_DATA__</script>
<script id="team-data" type="application/json">__TEAM_DATA__</script>
<script>
(function(){
  "use strict";
  var report=JSON.parse(document.getElementById("report-data").textContent);
  var catalog=JSON.parse(document.getElementById("team-data").textContent);
  var teams=report.rows.filter(function(row){return row.type==="team_pair"&&row.period==="all"&&row.sampleSize>0;});
  var selectedType="team_pair";
  var selectedFeature=teams.slice().sort(function(a,b){
    return b.sampleSize-a.sampleSize||Math.abs(b.pointDiff)-Math.abs(a.pointDiff)||a.entityA.name.localeCompare(b.entityA.name,"ru");
  })[0];
  var byId=function(id){return document.getElementById(id);};
  var safe=function(value){return String(value==null?"":value).replace(/[&<>"']/g,function(char){
    return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[char];
  });};
  var teamInfo=function(name){
    var key=String(name||"").trim().toLocaleLowerCase("ru-RU");
    return catalog.find(function(team){
      return [team.code,team.slug].concat(team.names||[]).some(function(label){return String(label).toLocaleLowerCase("ru-RU")===key;});
    })||null;
  };
  var badge=function(name,size){
    var team=teamInfo(name);
    if(!team)return '<span class="team-mark '+(size||"medium")+'" aria-hidden="true">?</span>';
    return '<span class="team-mark '+(size||"medium")+'" style="--team-primary:'+safe(team.primary)+'"><img data-team-logo="'+safe(team.code)+'" src="'+team.image+'" alt="" decoding="async"></span>';
  };
  var signed=function(value){return value>0?"+":"";};
  var record=function(summary){return summary.wins+"-"+summary.losses+"-"+summary.ties;};
  var periodName=function(row){return row.period==="all"?"Все сезоны":row.period.replace("season_","Сезон ");};
  var topTeam=function(row){return row.pointDiff>0?row.entityA.name:row.pointDiff<0?row.entityB.name:"обе команды";};
  function renderHeader(){
    byId("snapshot").innerHTML="СЕЗОН "+safe(report.seasonNumber)+" / НЕДЕЛЯ "+safe(report.completedThroughWeek)+"<small>"+report.summary.includedGames+" матчей в истории · снимок "+safe(report.snapshotId)+"</small>";
    byId("cycle-strip").innerHTML="<span>Сезон "+safe(report.seasonNumber)+" · завершено по неделе "+safe(report.completedThroughWeek)+"</span><span>· "+report.summary.activeSeasonGames+" актуальных матчей в срезе</span>";
    byId("lead-summary").textContent="Самая полная история пары: "+selectedFeature.entityA.name+" и "+selectedFeature.entityB.name+" · "+selectedFeature.sampleSize+" игры · преимущество "+topTeam(selectedFeature)+".";
    byId("footer-snapshot").textContent="snapshotId "+report.snapshotId+" · weekIndex "+report.weekIndex;
  }
  function renderTrend(row){
    var history=row.timeline||[];
    var width=700,height=285,left=52,right=674,zeroY=142;
    var maxAbs=Math.max(7,Math.ceil(Math.max.apply(null,[0].concat(history.map(function(game){return Math.abs(game.margin);}))) / 5)*5);
    var top=35,bottom=245,span=(bottom-top)/2;
    var x=function(index){return history.length<2?(left+right)/2:left+index*(right-left)/(history.length-1);};
    var y=function(value){return zeroY-(value/maxAbs)*span;};
    var points=history.map(function(game,index){return {game:game,x:x(index),y:y(game.margin)};});
    var svg='<svg class="trend-svg" viewBox="0 0 '+width+' '+height+'" role="img" aria-label="Разница очков в '+history.length+' встречах пары '+safe(row.entityA.name)+' и '+safe(row.entityB.name)+'">';
    svg+='<line class="gridline" x1="'+left+'" y1="'+top+'" x2="'+right+'" y2="'+top+'"></line>';
    svg+='<line class="gridline" x1="'+left+'" y1="'+bottom+'" x2="'+right+'" y2="'+bottom+'"></line>';
    svg+='<line class="baseline" x1="'+left+'" y1="'+zeroY+'" x2="'+right+'" y2="'+zeroY+'"></line>';
    svg+='<text x="3" y="'+(top+4)+'" font-size="12" font-weight="700">+'+maxAbs+'</text>';
    svg+='<text x="22" y="'+(zeroY+4)+'" font-size="12" font-weight="700">0</text>';
    svg+='<text x="6" y="'+(bottom+4)+'" font-size="12" font-weight="700">-'+maxAbs+'</text>';
    if(points.length>1){
      svg+='<polyline class="trendline" points="'+points.map(function(point){return point.x+","+point.y;}).join(" ")+'"></polyline>';
    }
    points.forEach(function(point,index){
      var game=point.game;
      var teamName=game.teamForA||row.entityA.name;
      var team=teamInfo(teamName);
      var fill=game.margin>0?"#cfe8f4":game.margin<0?"#f2d1d0":"#e7e2d7";
      var delta=signed(game.margin)+game.margin;
      var gameLabel="С"+game.seasonNumber+" · Н"+game.weekNumber+(game.postseason?" · ПО":"");
      svg+='<rect class="point-square" x="'+(point.x-21)+'" y="'+(point.y-21)+'" width="42" height="42" rx="3" fill="'+fill+'"></rect>';
      if(team){
        svg+='<image href="'+team.image+'" x="'+(point.x-16)+'" y="'+(point.y-16)+'" width="32" height="32" preserveAspectRatio="xMidYMid meet"></image>';
      }else{
        svg+='<text x="'+point.x+'" y="'+(point.y+5)+'" text-anchor="middle" font-size="13" font-weight="700">'+safe(String(teamName).slice(0,3))+'</text>';
      }
      var labelY=point.y<72?point.y+39:point.y-27;
      svg+='<text x="'+point.x+'" y="'+labelY+'" text-anchor="middle" font-size="13" font-weight="700">'+safe(delta)+'</text>';
      svg+='<text x="'+point.x+'" y="270" text-anchor="middle" font-size="11">'+safe(gameLabel)+'</text>';
    });
    if(!points.length)svg+='<text x="350" y="145" text-anchor="middle" font-size="14">Нет игр в этом срезе</text>';
    svg+='</svg>';
    byId("trend-chart").innerHTML=svg;
    byId("trend-pair").textContent=row.entityA.name+" / "+row.entityB.name;
  }
  function renderFeature(row){
    if(!row)return;
    selectedFeature=row;
    var a=row.entityA.name,b=row.entityB.name;
    var leader=row.wins>row.losses?a:row.losses>row.wins?b:"равный баланс";
    var title=leader==="равный баланс"?"Равная серия: "+a+" и "+b:leader+" впереди "+(leader===a?b:a)+" в серии";
    var biggest=row.largestWin&&row.largestWin.margin!==null?row.largestWin.winner+" "+row.largestWin.winnerScore+":"+row.largestWin.loserScore+" "+row.largestWin.loser:"нет побед";
    byId("page-title").textContent=title;
    byId("feature-title").textContent=a+" против "+b;
    byId("feature-kicker").textContent=row.type==="gm_pair"?"Подтверждённая история GM":"Очное противостояние";
    byId("feature-period").textContent=periodName(row)+" · "+row.sampleSize+" игр";
    byId("faceoff").innerHTML=
      '<div class="face-side">'+badge(row.type==="team_pair"?a:(row.timeline[0]||{}).teamForA,"medium")+'<div><span class="face-name">'+safe(a)+'</span><span class="face-record">'+row.wins+' побед · '+row.ties+' ничьих</span></div></div>'+
      '<div class="series-score" aria-label="'+safe(record(row))+'"><span>'+row.wins+'</span><i>:</i><span>'+row.losses+'</span></div>'+
      '<div class="face-side right">'+badge(row.type==="team_pair"?b:(row.timeline[0]||{}).teamForB,"medium")+'<div><span class="face-name">'+safe(b)+'</span><span class="face-record">'+row.losses+' побед · '+row.ties+' ничьих</span></div></div>';
    var diff=row.pointDiff;
    byId("series-meta").innerHTML=
      '<span><strong>'+row.sampleSize+'</strong> встреч</span>'+
      '<span><strong class="'+(diff>0?"advantage":diff<0?"disadvantage":"balanced")+'">'+signed(diff)+diff+'</strong> очков за серию</span>'+
      '<span><strong>'+row.closeGames+'</strong> близких игр ≤'+report.summary.closeMargin+'</span>'+
      '<span><strong>'+safe(biggest)+'</strong> крупнейшая победа</span>';
    var history=(row.timeline||[]).slice(-4).reverse();
    byId("timeline").innerHTML='<div class="timeline-title">Последние встречи</div>'+history.map(function(game){
      var sideA=game.teamForA||game.homeTeam,sideB=game.teamForB||game.awayTeam;
      var label="Сезон "+game.seasonNumber+" · неделя "+game.weekNumber+(game.postseason?" · плей-офф":"");
      return '<div class="game-line"><span class="game-period">'+safe(label)+'</span><div class="game-result">'+
        '<span class="game-team">'+badge(sideA,"small")+'<span class="team-label">'+safe(sideA)+'</span></span>'+
        '<span class="game-score">'+game.scoreA+":"+game.scoreB+'</span>'+
        '<span class="game-team">'+badge(sideB,"small")+'<span class="team-label">'+safe(sideB)+'</span></span>'+
      '</div></div>';
    }).join("");
    renderTrend(row);
    byId("lead-summary").textContent=row.sampleSize+" игры · "+record(row)+" по победам · разница "+signed(row.pointDiff)+row.pointDiff+" очков · последняя серия: "+leader+".";
  }
  function renderResults(){
    var query=byId("search").value.trim().toLocaleLowerCase("ru-RU");
    var period=byId("period-filter").value;
    var scope=byId("scope-filter").value;
    var rows=report.rows.filter(function(row){
      if(row.type!==selectedType)return false;
      if(period==="all"?row.period!=="all":row.period!==period)return false;
      var summary=scope==="overall"?row:row[scope];
      if(!summary||summary.sampleSize===0)return false;
      return !query||[row.entityA.name,row.entityB.name].concat(row.teamMatchups||[],row.divisionName||"").join(" ").toLocaleLowerCase("ru-RU").includes(query);
    }).sort(function(a,b){
      var sa=scope==="overall"?a:a[scope],sb=scope==="overall"?b:b[scope];
      return sb.sampleSize-sa.sampleSize||Math.abs(sb.pointDiff)-Math.abs(sa.pointDiff)||a.entityA.name.localeCompare(b.entityA.name,"ru");
    });
    byId("results-count").textContent=rows.length+" встреч";
    if(!rows.length){
      byId("results").innerHTML='<div class="empty">В выбранном срезе подтверждённых встреч нет.</div>';
      return;
    }
    byId("results").innerHTML=rows.map(function(row){
      var summary=scope==="overall"?row:row[scope];
      var teamA=row.type==="team_pair"?row.entityA.name:((row.timeline[0]||{}).teamForA||"");
      var teamB=row.type==="team_pair"?row.entityB.name:((row.timeline[0]||{}).teamForB||"");
      var sub=row.type==="gm_pair"?(row.teamMatchups||[]).join(" · "):(row.divisionName||"разные дивизионы");
      var diff=summary.pointDiff;
      var diffClass=diff>0?"advantage":diff<0?"disadvantage":"balanced";
      var label=row.type==="gm_pair"?"подтверждённые GM":"пары команд";
      return '<button type="button" class="result-row" data-id="'+safe(row.id)+'" aria-pressed="'+(selectedFeature.id===row.id?'true':'false')+'">'+
        '<span class="result-names">'+badge(teamA,"small")+'<span class="result-name-block"><span class="result-name">'+safe(row.entityA.name)+' / '+safe(row.entityB.name)+'</span><span class="result-sub">'+safe(sub)+'</span></span>'+badge(teamB,"small")+'</span>'+
        '<span class="record-cell"><span class="result-value">'+safe(record(summary))+'</span><span class="result-label">'+summary.sampleSize+' игр</span></span>'+
        '<span class="margin-cell"><span class="result-value '+diffClass+'">'+signed(diff)+diff+'</span><span class="result-label">разница очков</span></span>'+
        '<span class="close-cell"><span class="result-value">'+summary.closeGames+'</span><span class="result-label">близких ≤'+report.summary.closeMargin+'</span></span>'+
        '<span class="latest-cell"><span class="result-value">'+safe((summary.currentStreak||row.currentStreak).count?((summary.currentStreak||row.currentStreak).result==="W"?row.entityA.name:(summary.currentStreak||row.currentStreak).result==="L"?row.entityB.name:"ничья"):"-")+'</span><span class="result-label">последняя серия</span></span>'+
        '<span class="row-arrow" aria-hidden="true">↗</span><span class="sr-only">'+safe(label)+'. Открыть график этой пары.</span></button>';
    }).join("");
    byId("results").querySelectorAll(".result-row").forEach(function(button){
      button.addEventListener("click",function(){
        var row=report.rows.find(function(item){return item.id===button.getAttribute("data-id");});
        if(row)renderFeature(row);
        byId("results").querySelectorAll(".result-row").forEach(function(item){item.setAttribute("aria-pressed",item===button?"true":"false");});
      });
    });
  }
  var seasonNumbers=Array.from(new Set(report.rows.filter(function(row){return row.type==="team_pair"&&row.period.indexOf("season_")===0;}).map(function(row){return Number(row.period.slice(7));}))).sort();
  seasonNumbers.forEach(function(season){
    var option=document.createElement("option");
    option.value="season_"+season;
    option.textContent="Сезон "+season;
    byId("period-filter").appendChild(option);
  });
  byId("teams-tab").addEventListener("click",function(){
    selectedType="team_pair";
    byId("teams-tab").setAttribute("aria-pressed","true");
    byId("gm-tab").setAttribute("aria-pressed","false");
    renderResults();
  });
  byId("gm-tab").addEventListener("click",function(){
    selectedType="gm_pair";
    byId("teams-tab").setAttribute("aria-pressed","false");
    byId("gm-tab").setAttribute("aria-pressed","true");
    renderResults();
  });
  byId("search").addEventListener("input",renderResults);
  byId("period-filter").addEventListener("change",renderResults);
  byId("scope-filter").addEventListener("change",renderResults);
  byId("limitations").innerHTML=report.limitations.map(function(item){return "<li>"+safe(item)+"</li>";}).join("");
  byId("sources").innerHTML=report.sources.map(function(source){
    return "<div><strong>Сезон "+source.seasonNumber+" · "+safe(source.snapshotId)+"</strong><br>"+source.files.map(function(file){return safe(file.path);}).join(" · ")+"<br>Карта GM: sourceWeek "+source.gmMapSourceWeek+"</div>";
  }).join("");
  renderHeader();
  renderFeature(selectedFeature);
  renderResults();
})();
</script>
</body>
</html>"""
    return template.replace("__REPORT_DATA__", report_data).replace("__TEAM_DATA__", team_data)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path, help="корень конкретного worktree")
    parser.add_argument("--out", required=True, type=Path, help="каталог для report.json и index.html")
    args = parser.parse_args(argv)
    root = args.root.resolve()
    out = args.out if args.out.is_absolute() else root / args.out
    try:
        report = build_report(root)
        out.mkdir(parents=True, exist_ok=True)
        (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (out / "index.html").write_text(render_html(report), encoding="utf-8")
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
        parser.error(str(exc))
    print(f"Отчёт: {out / 'index.html'}")
    print(f"Данные: {out / 'report.json'}")
    print(f"Игры: {report['summary']['includedGames']}; пары команд: {report['summary']['teamPairRows']}; строки GM: {report['summary']['confirmedGmPairRows']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

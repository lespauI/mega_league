"""Build a self-contained GM efficiency report from a validated snapshot."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from typing import Any, Iterable

from mega.experiments import ASSET_DIR
from mega.inputs.cycle import CycleContext, canonical_input_sha256
from mega.inputs.elo import normalize_team_name, read_elo_map
from mega.inputs.games import is_active_regular_season_game, is_force_win


COMPLETE_STATUSES = {"2", "3", "4"}
OUTPUT_SOURCES = ("output/power_rankings_roster.csv", "output/team_aggregated_stats.csv")


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", newline="", encoding="utf-8-sig") as stream:
        return list(csv.DictReader(stream, strict=True))


def _number(row: dict[str, Any], key: str, *, required: bool = True) -> float | None:
    raw = row.get(key)
    if raw is None or str(raw).strip() == "":
        if required:
            raise ValueError(f"Missing numeric value {key!r} in {row!r}")
        return None
    try:
        value = float(raw)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid numeric value for {key}: {raw!r}") from exc
    if not math.isfinite(value):
        raise ValueError(f"Non-finite numeric value for {key}: {raw!r}")
    return value


def _int(row: dict[str, Any], key: str, *, default: int | None = None) -> int:
    value = _number(row, key, required=default is None)
    if value is None:
        return int(default or 0)
    if not value.is_integer():
        raise ValueError(f"Expected integer {key}, got {value}")
    return int(value)


def _round(value: float | None, digits: int = 4) -> float | None:
    return round(value, digits) if value is not None else None


def accumulate_records(
    teams: list[dict[str, Any]],
    games: Iterable[dict[str, Any]],
    season_index: int,
    export_week_index: int,
) -> tuple[dict[str, dict[str, float | int]], dict[str, int]]:
    """Count eligible completed results from the current regular-season slice."""
    records: dict[str, dict[str, float | int]] = {}
    for team in teams:
        name = str(team.get("displayName") or team.get("teamName") or "").strip()
        key = normalize_team_name(name)
        if not key or key in records:
            raise ValueError(f"Missing or duplicate team name in roster input: {name!r}")
        records[key] = {"wins": 0, "losses": 0, "ties": 0, "games": 0,
                        "pointsFor": 0, "pointsAgainst": 0}

    counts = {"completedGamesInScope": 0, "forceWinGamesExcluded": 0,
              "eligibleGames": 0, "completedGamesBeyondExportWeek": 0}
    seen_ids: set[str] = set()
    for game in games:
        if not is_active_regular_season_game(game, season_index):
            continue
        status = str(game.get("status", "")).strip()
        if status not in COMPLETE_STATUSES:
            continue
        week_index = _int(game, "weekIndex")
        if week_index > export_week_index:
            counts["completedGamesBeyondExportWeek"] += 1
            continue
        game_id = str(game.get("id") or "").strip()
        if not game_id or game_id in seen_ids:
            raise ValueError(f"Missing or duplicate active game id: {game_id!r}")
        seen_ids.add(game_id)
        home = normalize_team_name(str(game.get("homeTeam") or ""))
        away = normalize_team_name(str(game.get("awayTeam") or ""))
        if home not in records or away not in records or home == away:
            raise ValueError(f"Game {game_id} has unknown or repeated teams")
        counts["completedGamesInScope"] += 1
        # Validate flags before using the shared exclusion policy.
        normalized_game = dict(game)
        normalized_game.setdefault("home_fw", "False")
        normalized_game.setdefault("away_fw", "False")
        if is_force_win(normalized_game):
            counts["forceWinGamesExcluded"] += 1
            continue

        home_score = _int(game, "homeScore")
        away_score = _int(game, "awayScore")
        counts["eligibleGames"] += 1
        for key, scored, allowed in ((home, home_score, away_score), (away, away_score, home_score)):
            record = records[key]
            record["games"] += 1
            record["pointsFor"] += scored
            record["pointsAgainst"] += allowed
            if scored > allowed:
                record["wins"] += 1
            elif scored < allowed:
                record["losses"] += 1
            else:
                record["ties"] += 1
    return records, counts


def fit_line(points: list[tuple[float, float]]) -> dict[str, float | str]:
    """Fit an unweighted least-squares line; fall back to the mean if x is constant."""
    if not points:
        raise ValueError("Cannot fit a trend without observations")
    mean_x = sum(x for x, _ in points) / len(points)
    mean_y = sum(y for _, y in points) / len(points)
    variance = sum((x - mean_x) ** 2 for x, _ in points)
    if variance == 0:
        return {"slope": 0.0, "intercept": mean_y, "method": "constant-x mean fallback"}
    slope = sum((x - mean_x) * (y - mean_y) for x, y in points) / variance
    return {"slope": slope, "intercept": mean_y - slope * mean_x,
            "method": "unweighted ordinary least squares"}


def _trend_result(line: dict[str, float | str] | None, x: float | None,
                  observed: float | None, games: int) -> dict[str, Any]:
    if line is None or x is None or observed is None or games <= 0:
        reason = "Нет учтённых завершённых игр" if games <= 0 else "Не хватает значения силы"
        return {"rawExpectedWinPct": None, "expectedWinPct": None, "differencePp": None,
                "winsEquivalent": None, "boundaryClamped": False, "nullReason": reason}
    raw = float(line["intercept"]) + float(line["slope"]) * x
    bounded = min(1.0, max(0.0, raw))
    difference = observed - bounded
    return {"rawExpectedWinPct": _round(raw * 100, 4),
            "expectedWinPct": _round(bounded * 100, 4),
            "differencePp": _round(difference * 100, 4),
            "winsEquivalent": _round(difference * games, 4),
            "boundaryClamped": bounded != raw,
            "nullReason": None}


def _make_tiers(teams: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    eligible = [team for team in teams if team.get("overallScore") is not None]
    ordered = sorted(eligible, key=lambda row: (-float(row["overallScore"]), row["team"]))
    tiers: dict[str, dict[str, Any]] = {}
    for index, team in enumerate(ordered):
        tier_number = min(4, (index * 4) // max(1, len(ordered)) + 1)
        tiers[team["id"]] = {"number": tier_number, "name": f"Квартиль {tier_number}",
                             "rank": index + 1, "teamCount": len(ordered)}
    return tiers


def _efficiency(value: float | None, denominator: float | None, unit: str,
                baseline: float | None, *, higher_is_better: bool,
                null_reason: str | None = None) -> dict[str, Any]:
    if value is None:
        return {"value": None, "denominator": denominator, "unit": unit,
                "tierReference": baseline, "difference": None,
                "higherIsBetter": higher_is_better,
                "nullReason": null_reason or "Нет нужного значения в источнике"}
    if baseline is None:
        return {"value": _round(value), "denominator": denominator, "unit": unit,
                "tierReference": None, "difference": None,
                "higherIsBetter": higher_is_better,
                "nullReason": "В этом квартиле нет значений для сравнения"}
    return {"value": _round(value), "denominator": denominator, "unit": unit,
            "tierReference": _round(baseline), "difference": _round(value - baseline),
            "higherIsBetter": higher_is_better, "nullReason": None}


def analyze_snapshot(
    *,
    context: CycleContext,
    teams: list[dict[str, Any]],
    games: list[dict[str, Any]],
    elo_map: dict[str, float],
    stats_rows: list[dict[str, Any]],
    roster_rows: list[dict[str, Any]],
    sources: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Create the report model without reading or writing files."""
    records, game_counts = accumulate_records(
        teams, games, context.csv_season_index, context.export_week_index
    )
    roster_by_name: dict[str, float] = {}
    for row in roster_rows:
        key = normalize_team_name(str(row.get("team_name") or ""))
        if not key or key in roster_by_name:
            raise ValueError(f"Missing or duplicate roster-ranking team: {row!r}")
        roster_by_name[key] = _number(row, "overall_score")  # type: ignore[assignment]

    stats_by_name: dict[str, dict[str, Any]] = {}
    for row in stats_rows:
        key = normalize_team_name(str(row.get("team") or ""))
        if not key or key in stats_by_name:
            raise ValueError(f"Missing or duplicate aggregate-stats team: {row!r}")
        stats_by_name[key] = row

    rows: list[dict[str, Any]] = []
    for team in teams:
        name = str(team.get("displayName") or team.get("teamName") or "").strip()
        key = normalize_team_name(name)
        abbr = str(team.get("abbrName") or "").strip()
        stable_part = str(team.get("teamId") or team.get("id") or abbr or key).strip()
        record = records[key]
        game_count = int(record["games"])
        actual = ((int(record["wins"]) + 0.5 * int(record["ties"])) / game_count
                  if game_count else None)
        roster_score = roster_by_name.get(key)
        elo = elo_map.get(key)
        stats = stats_by_name.get(key)
        if stats is not None:
            stat_games = _int(stats, "performance_games")
            if stat_games != game_count:
                raise ValueError(f"Performance game count mismatch for {name}: games CSV={game_count}, stats={stat_games}")
            pass_attempts = _number(stats, "pass_att", required=False)
            pass_yards = _number(stats, "pass_yds", required=False)
            rush_attempts = _number(stats, "rush_att", required=False)
            rush_yards = _number(stats, "rush_yds", required=False)
        else:
            pass_attempts = pass_yards = rush_attempts = rush_yards = None

        rows.append({
            "id": f"team:{stable_part}", "team": name, "abbreviation": abbr or None,
            "sampleSize": {"games": game_count},
            "record": {"wins": int(record["wins"]), "losses": int(record["losses"]),
                       "ties": int(record["ties"]), "winPct": _round(actual)},
            "overallScore": _round(roster_score), "elo": _round(elo, 2),
            "sourceValues": {"pointsFor": int(record["pointsFor"]),
                             "pointsAgainst": int(record["pointsAgainst"]),
                             "passingYards": _round(pass_yards), "passingAttempts": _round(pass_attempts),
                             "rushingYards": _round(rush_yards), "rushingAttempts": _round(rush_attempts)},
            "scoreTrend": None, "eloTrend": None, "tier": None, "efficiency": {},
            "nullReasons": {"overallScore": None if roster_score is not None else "Нет строки рейтинга состава",
                            "elo": None if elo is not None else "Нет объявленного рейтинга ELO",
                            "teamStats": None if stats is not None else "Нет проверенной строки агрегированной статистики"},
        })

    score_points = [(float(row["overallScore"]), float(row["record"]["winPct"]))
                    for row in rows if row["overallScore"] is not None and row["record"]["winPct"] is not None]
    elo_points = [(float(row["elo"]), float(row["record"]["winPct"]))
                  for row in rows if row["elo"] is not None and row["record"]["winPct"] is not None]
    score_line = fit_line(score_points) if score_points else None
    elo_line = fit_line(elo_points) if elo_points else None
    for row in rows:
        games_played = int(row["sampleSize"]["games"])
        actual = row["record"]["winPct"]
        row["scoreTrend"] = _trend_result(score_line, row["overallScore"], actual, games_played)
        row["eloTrend"] = _trend_result(elo_line, row["elo"], actual, games_played)

    tiers = _make_tiers(rows)
    for row in rows:
        row["tier"] = tiers.get(row["id"])

    metric_inputs: dict[str, dict[str, tuple[float | None, float | None, str, bool, str | None]]] = {}
    for row in rows:
        games_played = int(row["sampleSize"]["games"])
        facts: dict[str, tuple[float | None, float | None, str, bool, str | None]] = {}
        if games_played:
            facts["offense"] = (int(records[normalize_team_name(row["team"])] ["pointsFor"]) / games_played,
                                float(games_played), "очков за игру", True, None)
            facts["defense"] = (int(records[normalize_team_name(row["team"])] ["pointsAgainst"]) / games_played,
                                float(games_played), "очков соперника за игру", False, None)
        else:
            facts["offense"] = (None, float(games_played), "очков за игру", True, "Нет учтённых завершённых игр")
            facts["defense"] = (None, float(games_played), "очков соперника за игру", False, "Нет учтённых завершённых игр")
        passing_yards = row["sourceValues"]["passingYards"]
        passing_attempts = row["sourceValues"]["passingAttempts"]
        rushing_yards = row["sourceValues"]["rushingYards"]
        rushing_attempts = row["sourceValues"]["rushingAttempts"]
        facts["passing"] = ((passing_yards / passing_attempts if passing_yards is not None and passing_attempts else None),
                             passing_attempts, "ярдов за попытку", True,
                             "Нет попыток паса или проверенной статистики паса" if not passing_attempts else None)
        facts["rushing"] = ((rushing_yards / rushing_attempts if rushing_yards is not None and rushing_attempts else None),
                            rushing_attempts, "ярдов за вынос", True,
                            "Нет попыток выноса или проверенной статистики выноса" if not rushing_attempts else None)
        metric_inputs[row["id"]] = facts

    metric_bases: dict[str, dict[int, float | None]] = {metric: {} for metric in ("offense", "defense", "passing", "rushing")}
    for metric in metric_bases:
        for tier_number in range(1, 5):
            values = [facts[metric][0] for row in rows if row.get("tier") and row["tier"]["number"] == tier_number
                      for facts in [metric_inputs[row["id"]]] if facts[metric][0] is not None]
            metric_bases[metric][tier_number] = sum(values) / len(values) if values else None

    for row in rows:
        tier_number = row["tier"]["number"] if row.get("tier") else None
        for metric, (value, denominator, unit, higher_is_better, reason) in metric_inputs[row["id"]].items():
            baseline = metric_bases[metric].get(tier_number) if tier_number is not None else None
            row["efficiency"][metric] = _efficiency(value, denominator, unit, baseline,
                                                     higher_is_better=higher_is_better,
                                                     null_reason=reason)

    rows.sort(key=lambda row: row["team"].casefold())
    observed_game_counts = [int(row["sampleSize"]["games"]) for row in rows
                            if int(row["sampleSize"]["games"]) > 0]
    min_team_games = min(observed_game_counts) if observed_game_counts else None
    max_team_games = max(observed_game_counts) if observed_game_counts else None
    completed_week_labels = sorted({int(game["weekIndex"]) + 1 for game in games
                                    if is_active_regular_season_game(game, context.csv_season_index)
                                    and str(game.get("status", "")).strip() in COMPLETE_STATUSES
                                    and int(game.get("weekIndex") or 0) <= context.export_week_index
                                    and not is_force_win({**game, "home_fw": game.get("home_fw", "False"),
                                                          "away_fw": game.get("away_fw", "False")})})
    return {
        "feature": "gm", "schemaVersion": 1, "snapshotId": context.snapshot_id,
        "seasonIndex": context.csv_season_index, "weekIndex": context.export_week_index,
        "edition": context.edition, "displaySeason": context.display_season,
        "calendarYear": context.calendar_year, "completedThroughWeek": context.completed_through_week,
        "weekLabel": context.export_week_index + 1,
        "period": {"stage": "regular season", "firstCompletedWeek": min(completed_week_labels) if completed_week_labels else None,
                   "lastCompletedWeek": max(completed_week_labels) if completed_week_labels else None,
                   "weeksWithEligibleGames": completed_week_labels},
        "sample": {**game_counts, "teamCount": len(rows),
                   "teamGameSamples": {row["id"]: row["sampleSize"]["games"] for row in rows}},
        "sampleSensitivity": {
            "minTeamGames": min_team_games,
            "maxTeamGames": max_team_games,
            "oneWinLossSwingPpAtMinGames": _round(100 / min_team_games, 2) if min_team_games else None,
            "oneWinLossSwingPpAtMaxGames": _round(100 / max_team_games, 2) if max_team_games else None,
            "method": "One additional win or loss changes that team's observed Win% by 100 / eligible games percentage points; OLS is not refit as a counterfactual.",
        },
        "sources": sources or [],
        "limitations": [
            "Win% residuals are unweighted cross-team OLS descriptions, not calibrated forecasts or causal GM grades.",
            "Wins equivalent = residual Win% × this team's eligible game count; with only a few games it is volatile.",
            "Raw trend estimates outside 0–100% are retained as rawExpectedWinPct; displayed expectedWinPct is clamped to 0–100% and the residual uses that clamped value.",
            "Roster strength tiers are four rank quartiles by the current overall_score. Tier baselines are unweighted means across teams and are experimental.",
            "Offense/defense use points per eligible game; passing and rushing use verified season totals per attempt/carry. They do not adjust for opponent strength.",
            "Current team control periods are not verified; no results are attributed to a named GM.",
            "Force Win games are excluded for both teams from all performance comparisons; official standings remain untouched.",
        ],
        "models": {
            "overallScoreTrend": score_line,
            "eloTrend": elo_line,
            "trendMethod": "Unweighted ordinary least squares across teams with an eligible result and the strength value.",
            "tierMethod": "Sort teams by current roster overall_score, descending; split ranks into four equal groups (or near-equal groups).",
            "winPctAxis": [0, 100],
        },
        "rows": rows,
    }


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_report(root: Path) -> dict[str, Any]:
    root = root.resolve()
    context = CycleContext.from_file(root / "docs/data/import_metadata.json", root)
    build_manifest_path = root / "output/build_manifest.json"
    build_manifest = json.loads(build_manifest_path.read_text(encoding="utf-8"))
    if not build_manifest.get("complete") or build_manifest.get("snapshotId") != context.snapshot_id:
        raise ValueError("The complete output build does not match the active import snapshot")
    if int(build_manifest.get("csvSeasonIndex", -1)) != context.csv_season_index:
        raise ValueError("The output build season does not match the active import snapshot")

    artifact_paths = ["docs/data/import_metadata.json", "MEGA_teams.csv", "MEGA_games.csv", "mega_elo.csv", *OUTPUT_SOURCES]
    performance_manifest_path = root / "output/performance/manifest.json"
    artifact_paths.extend(("output/build_manifest.json", "output/performance/manifest.json"))
    hashes = build_manifest.get("artifacts", {})
    sources: list[dict[str, Any]] = []
    for relative in artifact_paths:
        path = root / relative
        actual = _sha256(path)
        expected = hashes.get(relative)
        if relative.startswith("output/") and relative != "output/build_manifest.json":
            if expected != actual:
                raise ValueError(f"Built artifact hash mismatch for {relative}")
        role = {
            "docs/data/import_metadata.json": "активный снимок, сезон, неделя и хеш-контракт",
            "MEGA_teams.csv": "идентификаторы и названия команд",
            "MEGA_games.csv": "счёт завершённых матчей регулярного сезона и флаги Force Win",
            "mega_elo.csv": f"начальный ELO из объявленной колонки Week {context.elo_source_week}+",
            "output/power_rankings_roster.csv": "текущий overall_score состава",
            "output/team_aggregated_stats.csv": "проверенные сезонные итоги паса и выноса",
            "output/build_manifest.json": "проверка снимка и хешей собранных артефактов",
            "output/performance/manifest.json": "проверка входов и результатов performance",
        }.get(relative, "проверенный источник")
        sources.append({"path": relative, "sha256": actual,
                        "role": role,
                        "canonicalSha256": canonical_input_sha256(path.read_bytes())
                        if relative in {"MEGA_teams.csv", "MEGA_games.csv", "mega_elo.csv"} else None})

    performance_manifest = json.loads(performance_manifest_path.read_text(encoding="utf-8"))
    if (not performance_manifest.get("complete")
            or int(performance_manifest.get("csvSeasonIndex", -1)) != context.csv_season_index):
        raise ValueError("Verified performance artifact is incomplete or for another season")
    for relative, expected in performance_manifest.get("inputHashes", {}).items():
        source_path = root / relative
        if not source_path.is_file() or _sha256(source_path) != expected:
            raise ValueError(f"Performance input hash mismatch for {relative}")
    for relative, expected in performance_manifest.get("outputHashes", {}).items():
        if relative.startswith("output/"):
            source_path = root / relative
            if not source_path.is_file():
                raise ValueError(f"Performance output is missing: {relative}")
            if _sha256(source_path) != expected:
                raise ValueError(f"Performance output hash mismatch for {relative}")

    teams = _read_csv(root / "MEGA_teams.csv")
    games = _read_csv(root / "MEGA_games.csv")
    roster_rows = _read_csv(root / "output/power_rankings_roster.csv")
    stats_rows = _read_csv(root / "output/team_aggregated_stats.csv")
    elo_map = read_elo_map(str(root / "mega_elo.csv"), source_week=context.elo_source_week,
                           root=root, season_index=context.csv_season_index)
    return analyze_snapshot(context=context, teams=teams, games=games, elo_map=elo_map,
                            stats_rows=stats_rows, roster_rows=roster_rows, sources=sources)


HTML = r'''<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="icon" href="data:,">
<meta name="theme-color" content="#faf6ec"><title>GM Efficiency — MEGA</title>
<style>
:root{color-scheme:light;--paper:#faf6ec;--ink:#171610;--muted:#625e54;--line:#d6d0c3;--red:#c91b23;--blue:#dcebf7;--blue-ink:#174b74;--rose:#f6d5d3;--rose-ink:#872128;--neutral:#e8e2d7;--serif:Georgia,"Times New Roman",serif;--sans:Arial,Helvetica,sans-serif;--heavy:"Arial Black",Arial,sans-serif}
*{box-sizing:border-box}html{background:var(--paper)}body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.52 var(--sans)}a{color:inherit}main{max-width:1320px;margin:auto;padding:0 34px 74px}h1,h2,h3,p{margin-top:0}h1,h2,h3{font-family:var(--heavy);font-weight:900}h1{font-size:clamp(3.2rem,7.8vw,7.6rem);line-height:.88;letter-spacing:-.075em;margin:19px 0 16px}h2{font-size:clamp(1.7rem,3vw,2.7rem);line-height:1.02;letter-spacing:-.045em;margin-bottom:9px}h3{font-size:1.12rem;line-height:1.2;margin-bottom:5px}.masthead{height:62px;border-bottom:1px solid var(--ink);display:flex;align-items:center;justify-content:space-between;font-family:var(--heavy);font-size:.8rem;letter-spacing:.13em}.masthead-mark{font-size:1.2rem;letter-spacing:-.06em}.masthead-side{font:700 .7rem var(--sans);letter-spacing:.15em;text-transform:uppercase}.red-rule{height:6px;background:var(--red);margin-top:6px}.eyebrow{font:900 .76rem var(--heavy);color:var(--red);letter-spacing:.13em;text-transform:uppercase}.dek{max-width:780px;font:1.22rem/1.4 var(--serif);margin-bottom:0}.period{font-size:.88rem;color:var(--muted);margin:18px 0 0}.hero{padding:32px 0 24px;border-bottom:1px solid var(--ink)}.hero-grid{display:grid;grid-template-columns:minmax(0,1fr) minmax(350px,.72fr);align-items:end;gap:36px}.headline-note{border-left:4px solid var(--red);padding:3px 0 3px 17px;font:1.05rem/1.4 var(--serif);max-width:510px;margin-bottom:8px}.leaders{display:grid;grid-template-columns:1fr 1fr;border-top:1px solid var(--line);margin-top:24px}.leader{padding:11px 16px 4px 0}.leader+ .leader{border-left:1px solid var(--line);padding-left:17px}.leader-label{display:block;color:var(--muted);font-size:.72rem;text-transform:uppercase;font-weight:700;letter-spacing:.08em}.leader strong{display:block;font:900 clamp(2.15rem,4vw,3.8rem)/1 var(--heavy);letter-spacing:-.08em;margin:5px 0}.leader-team{font-size:.9rem;font-weight:700}.section{padding:31px 0 34px;border-bottom:1px solid var(--ink)}.section-head{display:flex;align-items:end;justify-content:space-between;gap:20px;margin-bottom:8px}.section-index{font:900 .72rem var(--heavy);color:var(--red);letter-spacing:.12em}.section-copy{max-width:840px;color:var(--muted);font:1rem/1.5 var(--serif);margin:0 0 16px}.filterbar{display:flex;align-items:center;gap:14px;margin:17px 0 12px}.filterbar label{font-size:.82rem;font-weight:700}.filterbar input{width:min(330px,60vw);min-height:39px;border:1px solid var(--ink);border-radius:0;background:transparent;color:var(--ink);padding:7px 10px;font:inherit}.filterbar input:focus-visible,.table-scroll:focus-visible{outline:3px solid var(--red);outline-offset:3px}.filter-count{font-size:.8rem;color:var(--muted)}.plot-wrap{width:100%;overflow:hidden}.chart{display:block;width:100%;height:auto;overflow:visible}.chart text{fill:var(--ink);font:12px var(--sans)}.chart .grid{stroke:#ddd7cb;stroke-width:1}.chart .axis{stroke:var(--ink);stroke-width:1.3}.chart .trend{stroke:var(--ink);stroke-width:2;stroke-dasharray:7 6;fill:none}.chart .leader{stroke:#746d60;stroke-width:1;opacity:.8}.chart .point{fill:var(--ink);stroke:var(--paper);stroke-width:1.5}.chart .logo-square.good{fill:var(--blue)}.chart .logo-square.bad{fill:var(--rose)}.chart .logo-square.neutral{fill:var(--neutral)}.legend{display:flex;align-items:center;gap:21px;flex-wrap:wrap;margin-top:7px;font-size:.78rem;color:var(--muted)}.legend-item{display:flex;align-items:center;gap:7px}.legend-mark{width:15px;height:15px;display:inline-block}.legend-mark.blue{background:var(--blue)}.legend-mark.rose{background:var(--rose)}.legend-mark.dot{width:8px;height:8px;border-radius:50%;background:var(--ink)}.chart-note{font-size:.8rem;color:var(--muted);margin:10px 0 0}.secondary-chart{max-width:1000px}.team-table{margin-top:18px}.table-scroll{overflow:auto;border-top:2px solid var(--ink);border-bottom:1px solid var(--ink)}table{border-collapse:collapse;width:100%;min-width:1030px;font-size:.86rem}th,td{text-align:left;padding:10px 9px;border-bottom:1px solid var(--line);vertical-align:top}th{font:900 .68rem/1.2 var(--heavy);text-transform:uppercase;letter-spacing:.045em;background:var(--paper);position:sticky;top:0}tr:last-child td{border-bottom:0}tbody tr:hover{background:#f2ede1}.teamcell{display:flex;align-items:center;gap:9px;min-width:130px}.teamcell img{width:25px;height:25px;object-fit:contain}.team-name{display:block;font-weight:700}.cell-sub{display:block;color:var(--muted);font-size:.75rem}.delta{font-weight:700;white-space:nowrap}.good-text{color:var(--blue-ink)}.bad-text{color:var(--rose-ink)}.neutral-text{color:var(--muted)}.method-grid{display:grid;grid-template-columns:1fr 1fr;gap:34px}.method-grid h3{border-top:3px solid var(--red);padding-top:10px}.method-grid p{max-width:660px;font:1rem/1.55 var(--serif)}.method-grid p:last-child{margin-bottom:0}.source-list{display:grid;gap:7px;font-size:.75rem;overflow-wrap:anywhere}.source-list code{font:inherit;background:#f0ebdf;padding:2px 3px}.limitations{border-top:1px solid var(--line);margin-top:20px;padding-top:12px;color:var(--muted);font-size:.82rem}.footer{padding-top:25px;display:flex;justify-content:space-between;gap:20px;color:var(--muted);font-size:.72rem}.skip{position:absolute;left:-10000px;top:auto}.skip:focus{left:10px;top:10px;background:var(--paper);padding:8px;z-index:5}
@media(max-width:760px){main{padding:0 17px 48px}.masthead{height:54px}.masthead-side{max-width:110px;text-align:right;line-height:1.3}.hero{padding-top:25px}.hero-grid{grid-template-columns:1fr;gap:13px}.hero-note{max-width:600px}.headline-note{margin:0}.leaders{margin-top:19px}.leader strong{font-size:2.8rem}.section{padding:25px 0 28px}.section-head{display:block}.section-index{display:block;margin-bottom:8px}.method-grid{grid-template-columns:1fr;gap:20px}.filterbar{flex-wrap:wrap;gap:7px 12px}.filterbar input{flex:1;min-width:150px}.chart text{font-size:12px}.secondary-chart{max-width:none}.footer{display:block}.footer span{display:block;margin:4px 0}}
@media(max-width:400px){main{padding-left:12px;padding-right:12px}body{font-size:15px}.masthead-mark{font-size:1.05rem}.masthead-side{font-size:.61rem}h1{font-size:3.25rem}.dek{font-size:1.08rem}.leader{padding-right:8px}.leader+ .leader{padding-left:10px}.leader strong{font-size:2.25rem}.leader-label{font-size:.62rem}.leader-team{font-size:.79rem}.section-copy{font-size:.95rem}.chart-note{font-size:.73rem}}
</style>
</head>
<body><a class="skip" href="#teams">К таблице команд</a><main>
<div class="masthead"><span class="masthead-mark">MEGA</span><span class="masthead-side">League analytics · Madden 27</span></div><div class="red-rule"></div>
<header class="hero"><div class="hero-grid"><div><div class="eyebrow">GM Efficiency · сезонный срез</div><h1>GM<br>Efficiency</h1><p class="dek">Как результаты команд соотносятся с силой состава и стартовым ELO.</p><p class="period" id="period"></p></div><div class="hero-note"><p class="headline-note" id="takeaway"></p><div class="leaders" id="leaders" aria-label="Крайние отклонения от линии состава"></div></div></div></header>
<section class="section" aria-labelledby="score-title"><div class="section-head"><div><span class="section-index">01 / ОСНОВНОЙ СРЕЗ</span><h2 id="score-title">Результат и сила состава</h2></div></div><p class="section-copy">Каждая точка стоит на фактическом Win% команды и её текущем overall_score. Пунктир — линия OLS по этим данным; квадратный логотип вынесен от точки только для читаемости.</p>
<div class="filterbar"><label for="team-filter">Найти команду</label><input id="team-filter" type="search" autocomplete="off" placeholder="Название или код"><span id="filter-count" class="filter-count" aria-live="polite"></span></div><div class="plot-wrap"><div id="score-chart"></div></div>
<div class="legend"><span class="legend-item"><i class="legend-mark blue"></i>результат выше линии</span><span class="legend-item"><i class="legend-mark rose"></i>результат ниже линии</span><span class="legend-item"><i class="legend-mark dot"></i>точная координата команды</span></div><p class="chart-note">Цвет зависит от остатка к линии для выбранной метрики. «Победы эквивалент» — остаток Win% × число учтённых матчей.</p></section>
<section class="section" aria-labelledby="elo-title"><span class="section-index">02 / СВЕРКА</span><h2 id="elo-title">Тот же результат и стартовый ELO</h2><p class="section-copy">Та же фактическая ось Win%, но ожидание рассчитано отдельно по ELO. Шкала ELO следует диапазону данных снимка с небольшим полем по краям.</p><div class="plot-wrap secondary-chart"><div id="elo-chart"></div></div></section>
<section class="section" id="teams" aria-labelledby="teams-title"><span class="section-index">03 / ПО КОМАНДАМ</span><h2 id="teams-title">Все команды</h2><p class="section-copy">Для игровых метрик указаны факт, среднее команд своей группы по overall_score и разница. Для защиты ниже число пропущенных очков — лучше.</p><div class="table-scroll" role="region" aria-label="GM Efficiency по командам" tabindex="0"><table><thead><tr><th scope="col">Команда</th><th scope="col">Баланс</th><th scope="col">overall_score</th><th scope="col">ELO</th><th scope="col">К линии состава</th><th scope="col">К линии ELO</th><th scope="col">Атака</th><th scope="col">Защита</th><th scope="col">Пас</th><th scope="col">Вынос</th></tr></thead><tbody id="team-rows"></tbody></table></div></section>
<section class="section method-grid" aria-label="Метод и ограничения"><div><span class="section-index">МЕТОД</span><h2>Как читать</h2><h3>Формула результата</h3><p>Win% = (победы + 0,5 × ничьи) / учтённые игры. Отдельная невзвешенная OLS линия рассчитывается для текущего overall_score и для ELO из колонки, объявленной активными метаданными. Остаток = фактический Win% − ограниченное 0–100% ожидание линии.</p><p>Показанный прогноз ограничивается диапазоном 0–100%. В JSON исходная экстраполяция хранится отдельно; победы эквивалент используют ограниченное ожидание.</p></div><div><span class="section-index">МЕТРИКИ / ОГРАНИЧЕНИЯ</span><h2>Контекст данных</h2><h3>Сравнение с группой</h3><p>Команды разбиты на четыре квартиля по текущему roster overall_score. Атака и защита — очки за игру; пас и вынос — ярды за попытку. Групповые значения — простые средние командных показателей, без поправки на соперников.</p><p id="sensitivity"></p><p>Отклонение описывает текущую выборку и не означает причинный эффект работы GM. Исторические сроки управления людьми не проверены.</p></div></section>
<section class="section"><span class="section-index">ПРОИСХОЖДЕНИЕ</span><h2>Источники снимка</h2><div class="source-list" id="sources"></div><p class="limitations" id="limitations"></p></section>
<footer class="footer"><span>MEGA · Madden 27 · GM Efficiency</span><span id="snapshot"></span></footer></main>
<script id="report-data" type="application/json">__REPORT_JSON__</script>
<script>
(()=>{
  "use strict";
  const report=JSON.parse(document.getElementById("report-data").textContent);
  const fmt=(n,d=1)=>n===null||n===undefined?"—":Number(n).toFixed(d);
  const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;","\"":"&quot;","'":"&#39;"}[c]));
  const fmtSigned=(n,d=1)=>`${n>0?"+":""}${fmt(n,d)}`;
  const goodClass=(value,higher=true)=>value===null?"neutral-text":((value>=0)===higher?"good-text":"bad-text");
  const metricClass=(value,higher=true)=>value===null?"neutral":((value>=0)===higher?"good":"bad");
  document.getElementById("period").textContent=`${report.edition} · сезон ${report.displaySeason}, ${report.calendarYear} · регулярный сезон, недели ${report.period.firstCompletedWeek}–${report.period.lastCompletedWeek}. Учтено ${report.sample.eligibleGames} игр; Force Win исключены: ${report.sample.forceWinGamesExcluded}.`;
  const scoreRows=report.rows.filter(r=>r.scoreTrend.differencePp!==null).slice().sort((a,b)=>a.scoreTrend.differencePp-b.scoreTrend.differencePp);
  const worst=scoreRows[0],best=scoreRows[scoreRows.length-1];
  document.getElementById("takeaway").textContent=`${report.sample.eligibleGames} результатов за ${report.period.weeksWithEligibleGames.length} недели. Наибольший положительный остаток к линии состава у ${best.team}; отрицательный — у ${worst.team}. Это описание текущей выборки, а не оценка причин.`;
  document.getElementById("leaders").innerHTML=[[best,"Выше линии состава"],[worst,"Ниже линии состава"]].map(([r,label])=>`<div class="leader"><span class="leader-label">${label}</span><strong class="${goodClass(r.scoreTrend.differencePp)}">${fmtSigned(r.scoreTrend.differencePp)}<small> п.п.</small></strong><span class="leader-team">${esc(r.team)} · ${fmtSigned(r.scoreTrend.winsEquivalent,2)} побед эквивалент</span></div>`).join("");
  document.getElementById("snapshot").textContent=`Snapshot ${report.snapshotId} · weekIndex ${report.weekIndex}`;
  document.getElementById("sensitivity").textContent=`В этой выборке у команды ${report.sampleSensitivity.minTeamGames}–${report.sampleSensitivity.maxTeamGames} учтённых матчей. Один результат меняет наблюдаемый Win% на ${fmt(report.sampleSensitivity.oneWinLossSwingPpAtMaxGames)}–${fmt(report.sampleSensitivity.oneWinLossSwingPpAtMinGames)} п.п.; эта оценка не пересчитывает OLS как контрфактический сценарий.`;
  const eloValues=report.rows.map(r=>r.elo).filter(v=>v!==null);
  const eloMin=eloValues.length?Math.floor(Math.min(...eloValues)/100)*100-50:0;
  const eloMax=eloValues.length?Math.ceil(Math.max(...eloValues)/100)*100+50:100;
  const filter=document.getElementById("team-filter"),count=document.getElementById("filter-count"),tbody=document.getElementById("team-rows");
  function chart(id,key,xLabel,xMin,xMax,model,query){
    const node=document.getElementById(id),rows=report.rows.filter(r=>r[key]!==null&&r.record.winPct!==null&&(r.team+" "+(r.abbreviation||"")).toLocaleLowerCase("ru").includes(query));
    if(!rows.length){node.innerHTML='<p class="chart-note">Нет совпадающих команд для диаграммы.</p>';return;}
    const narrow=window.matchMedia("(max-width: 760px)").matches,W=narrow?390:1120,H=narrow?390:570,L=narrow?46:68,R=narrow?13:24,T=narrow?20:27,B=narrow?48:57,PW=W-L-R,PH=H-T-B,size=narrow?15:31,gap=narrow?3:5;
    const px=x=>L+(x-xMin)/(xMax-xMin||1)*PW,py=y=>T+(100-y)/100*PH;
    const valid=rows.map(r=>({row:r,x:px(r[key]),y:py(r.record.winPct*100)}));
    const crowds=valid.map(item=>({item,n:valid.filter(other=>Math.abs(other.x-item.x)<size*4&&Math.abs(other.y-item.y)<size*4).length})).sort((a,b)=>b.n-a.n||a.item.row.team.localeCompare(b.item.row.team));
    const placed=[];const step=size+gap,maxRadius=narrow?240:440;
    function candidates(){const list=[];for(let radius=step;radius<=maxRadius;radius+=step){for(let dx=-radius;dx<=radius;dx+=step){for(const dy of [-radius,radius])list.push([dx,dy]);}for(let dy=-radius+step;dy<radius;dy+=step){for(const dx of [-radius,radius])list.push([dx,dy]);}}return list;}
    const offsets=candidates();
    function place(x,y){for(const [dx,dy] of offsets){const cx=x+dx,cy=y+dy;if(cx<L+size/2||cx>W-R-size/2||cy<T+size/2||cy>H-B-size/2)continue;const clash=placed.some(p=>Math.abs(p.cx-cx)<size+gap&&Math.abs(p.cy-cy)<size+gap);if(!clash){placed.push({cx,cy});return {cx,cy};}}const cx=Math.max(L+size/2,Math.min(W-R-size/2,x)),cy=Math.max(T+size/2,Math.min(H-B-size/2,y));placed.push({cx,cy});return {cx,cy};}
    const layout=crowds.map(({item})=>({item,...place(item.x,item.y)}));
    let grid="";for(const tick of [0,25,50,75,100]){const y=py(tick);grid+=`<line class="grid" x1="${L}" x2="${W-R}" y1="${y}" y2="${y}"/><text x="${L-8}" y="${y+4}" text-anchor="end">${tick}%</text>`;}
    for(let i=0;i<=5;i++){const value=xMin+(xMax-xMin)*i/5;grid+=`<text x="${px(value)}" y="${H-25}" text-anchor="middle">${fmt(value,key==="elo"?0:1)}</text>`;}
    const y1=Number(model.intercept)+Number(model.slope)*xMin,y2=Number(model.intercept)+Number(model.slope)*xMax;
    const trend=`<defs><clipPath id="clip-${id}"><rect x="${L}" y="${T}" width="${PW}" height="${PH}"/></clipPath></defs><path class="trend" clip-path="url(#clip-${id})" d="M ${px(xMin)} ${py(y1*100)} L ${px(xMax)} ${py(y2*100)}"/>`;
    const marks=layout.map(({item,cx,cy})=>{const r=item.row,m=key==="overallScore"?r.scoreTrend:r.eloTrend,cls=m.differencePp===null?"neutral":m.differencePp>=0?"good":"bad",half=size/2,ex=Math.max(cx-half,Math.min(item.x,cx+half)),ey=Math.max(cy-half,Math.min(item.y,cy+half)),slug=(r.abbreviation||"").toLowerCase();return `<g class="team-mark"><title>${esc(r.team)}: Win% ${fmt(r.record.winPct*100)}; ${esc(xLabel)} ${fmt(r[key],key==="elo"?0:1)}; отклонение ${fmtSigned(m.differencePp)} п.п.</title><line class="leader" x1="${item.x}" y1="${item.y}" x2="${ex}" y2="${ey}"/><circle class="point" cx="${item.x}" cy="${item.y}" r="3.5"/><rect class="logo-square ${cls}" x="${cx-half}" y="${cy-half}" width="${size}" height="${size}"/><image href="assets/teams/${slug}.png" x="${cx-half+2}" y="${cy-half+2}" width="${size-4}" height="${size-4}" preserveAspectRatio="xMidYMid meet"/></g>`;}).join("");
    node.innerHTML=`<svg class="chart" viewBox="0 0 ${W} ${H}" role="img" aria-label="Фактический Win% команд по ${esc(xLabel)}, вертикальная ось от 0 до 100 процентов"><title>Фактический Win% по ${esc(xLabel)}</title>${grid}<line class="axis" x1="${L}" x2="${L}" y1="${T}" y2="${H-B}"/><line class="axis" x1="${L}" x2="${W-R}" y1="${H-B}" y2="${H-B}"/>${trend}${marks}<text x="${W/2}" y="${H-5}" text-anchor="middle">${esc(xLabel)}</text><text x="13" y="${H/2}" text-anchor="middle" transform="rotate(-90 13 ${H/2})">Фактический Win%</text></svg>`;
  }
  function trendCell(x){if(x.differencePp===null)return `<span class="neutral-text">—</span><span class="cell-sub">${esc(x.nullReason||"")}</span>`;return `<span class="delta ${goodClass(x.differencePp)}">${fmtSigned(x.differencePp)} п.п.</span><span class="cell-sub">${fmtSigned(x.winsEquivalent,2)} побед эквивалент</span><span class="cell-sub">линия ${fmt(x.expectedWinPct)}%</span>`;}
  function efficiencyCell(m){if(m.value===null)return `<span class="neutral-text">—</span><span class="cell-sub">${esc(m.nullReason||"")}</span>`;return `<span>${fmt(m.value,2)} ${esc(m.unit)}</span><span class="cell-sub">группа ${fmt(m.tierReference,2)} · n=${fmt(m.denominator,0)}</span><span class="delta ${goodClass(m.difference,m.higherIsBetter)}">Δ ${fmtSigned(m.difference,2)}</span>`;}
  function applyFilter(){const query=filter.value.trim().toLocaleLowerCase("ru");let shown=0;tbody.innerHTML=report.rows.filter(r=>(r.team+" "+(r.abbreviation||"")).toLocaleLowerCase("ru").includes(query)).map(r=>{shown++;return `<tr><td><span class="teamcell"><img src="assets/teams/${esc((r.abbreviation||"").toLowerCase())}.png" alt="" loading="lazy"><span><span class="team-name">${esc(r.team)}</span><span class="cell-sub">${esc(r.abbreviation||"")} · ${esc(r.tier?.name||"Без группы")}</span></span></span></td><td>${r.record.wins}–${r.record.losses}–${r.record.ties}<span class="cell-sub">${fmt(r.record.winPct===null?null:r.record.winPct*100)}% · n=${r.sampleSize.games}</span></td><td>${fmt(r.overallScore)}</td><td>${fmt(r.elo,0)}</td><td>${trendCell(r.scoreTrend)}</td><td>${trendCell(r.eloTrend)}</td><td>${efficiencyCell(r.efficiency.offense)}</td><td>${efficiencyCell(r.efficiency.defense)}</td><td>${efficiencyCell(r.efficiency.passing)}</td><td>${efficiencyCell(r.efficiency.rushing)}</td></tr>`;}).join("");count.textContent=`Показано ${shown} из ${report.rows.length}`;
    chart("score-chart","overallScore","overall_score",0,100,report.models.overallScoreTrend,query);chart("elo-chart","elo","стартовый ELO",eloMin,eloMax,report.models.eloTrend,query);
  }
  filter.addEventListener("input",applyFilter);applyFilter();
  document.getElementById("sources").innerHTML=report.sources.map(s=>`<div><code>${esc(s.path)}</code> · ${esc(s.role||"")} · SHA-256 <code>${esc(s.sha256)}</code></div>`).join("");
  document.getElementById("limitations").textContent=report.limitations.join(" ");
})();
</script></body></html>'''


def write_preview(report: dict[str, Any], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    source_assets = ASSET_DIR / "teams"
    target_assets = out_dir / "assets" / "teams"
    target_assets.mkdir(parents=True, exist_ok=True)
    for asset in source_assets.glob("*.png"):
        (target_assets / asset.name).write_bytes(asset.read_bytes())
    (out_dir / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    payload = json.dumps(report, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    page = HTML.replace("__REPORT_JSON__", payload)
    (out_dir / "index.html").write_text(page, encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."), help="Validated repository root")
    parser.add_argument("--out", type=Path, required=True, help="Directory for report.json and index.html")
    args = parser.parse_args(argv)
    report = load_report(args.root)
    out = args.out if args.out.is_absolute() else args.root / args.out
    write_preview(report, out)
    print(f"snapshot={report['snapshotId']} teams={len(report['rows'])} games={report['sample']['eligibleGames']}")
    print(f"report={out.resolve() / 'report.json'}")
    print(f"index={out.resolve() / 'index.html'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

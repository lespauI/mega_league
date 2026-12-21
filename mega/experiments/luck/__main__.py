"""Build a snapshot-bound, local Luck Index report."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import re
import shutil

from mega.experiments import ASSET_DIR
from mega.inputs.cycle import CycleContext
from mega.inputs.evidence_bundle import evidence_source
from mega.inputs.games import flag, is_active_regular_season_game
from mega.stats.performance import load_evidence
from mega.experiments.luck.presentation import render_html


COMPLETE_STATUSES = {"2", "3", "4"}
RANKINGS_PATH = "output/team_rankings_stats.csv"
SCHEMA_VERSION = 1


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _number(value, field: str) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid numeric value for {field}: {value!r}") from exc
    if not math.isfinite(result):
        raise ValueError(f"Non-finite numeric value for {field}")
    return result


def _team_slug(team: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", team.casefold()).strip("-")
    return slug or "team"


def active_completed_games(games: list[dict], season_index: int) -> list[dict]:
    """Select active regular-season results, using the shared replacement rule."""
    result = []
    seen = set()
    for game in games:
        if not is_active_regular_season_game(game, season_index):
            continue
        if str(game.get("status", "")).strip() not in COMPLETE_STATUSES:
            continue
        game_id = str(game.get("id", "")).strip()
        if not game_id or game_id in seen:
            raise ValueError(f"Missing or duplicate active game id: {game_id!r}")
        seen.add(game_id)
        result.append(game)
    return result


def build_rows(
    ranking_rows: list[dict],
    games: list[dict],
    captures: dict[str, dict],
    season_index: int,
) -> tuple[list[dict], list[dict]]:
    """Build team values from existing Pyth expectation and verified game stats."""
    teams: dict[str, dict] = {}
    seen_slugs = set()
    for row in ranking_rows:
        team = str(row.get("team", "")).strip()
        if not team or team in teams:
            raise ValueError(f"Missing or duplicate ranking team: {team!r}")
        slug = _team_slug(team)
        if slug in seen_slugs:
            raise ValueError(f"Team IDs collide after normalization: {team!r}")
        seen_slugs.add(slug)
        expected = _number(row["pythExpWinPct"], f"{team}.pythExpWinPct")
        if not 0 <= expected <= 1:
            raise ValueError(f"Pyth expectation outside 0-1 for {team}")
        teams[team] = {
            "id": f"team:{slug}",
            "team": team,
            "pythExpWinPct": expected,
            "record": {"wins": 0, "losses": 0, "ties": 0},
            "games": [],
        }

    report_games = []
    game_ids = set()
    for game in active_completed_games(games, season_index):
        game_id = str(game["id"])
        if game_id in game_ids:
            raise ValueError(f"Duplicate game id: {game_id}")
        game_ids.add(game_id)
        home, away = game["homeTeam"].strip(), game["awayTeam"].strip()
        if home not in teams or away not in teams:
            raise ValueError(f"Game {game_id} refers to an unknown team")
        home_score = int(game["homeScore"])
        away_score = int(game["awayScore"])
        is_force_win = flag(game.get("home_fw", "False")) or flag(game.get("away_fw", "False"))
        if is_force_win:
            continue
        capture = captures.get(game_id)
        if capture is None:
            raise ValueError(f"Missing verified game protocol for id={game_id}")
        sides = capture.get("sides", {})
        if sides.get("home", {}).get("team") != home or sides.get("away", {}).get("team") != away:
            raise ValueError(f"Verified game sides differ from export for id={game_id}")

        def metric(side: str, name: str):
            stats = sides[side].get("teamStats", {})
            value = stats.get(name)
            if value is None:
                return None
            return _number(value, f"game {game_id} {side}.{name}")

        home_to, away_to = metric("home", "tODiff"), metric("away", "tODiff")
        home_yards, away_yards = metric("home", "offTotalYds"), metric("away", "offTotalYds")
        margin = home_score - away_score
        close3, close8 = abs(margin) <= 3, abs(margin) <= 8
        home_result = "win" if margin > 0 else "loss" if margin < 0 else "tie"
        away_result = "win" if margin < 0 else "loss" if margin > 0 else "tie"
        home_to_loss = home_result == "win" and home_to is not None and home_to < 0
        away_to_loss = away_result == "win" and away_to is not None and away_to < 0
        home_yard_loss = home_result == "loss" and home_yards is not None and away_yards is not None and home_yards > away_yards
        away_yard_loss = away_result == "loss" and away_yards is not None and home_yards is not None and away_yards > home_yards
        item = {
            "id": f"game:{game_id}",
            "gameId": game_id,
            "weekIndex": int(game["weekIndex"]),
            "homeTeam": home,
            "awayTeam": away,
            "homeScore": home_score,
            "awayScore": away_score,
            "margin": margin,
            "closeWithin3": close3,
            "closeWithin8": close8,
            "homeTurnoverDiff": home_to,
            "awayTurnoverDiff": away_to,
            "homeTotalYards": home_yards,
            "awayTotalYards": away_yards,
            "homeWinWithNegativeTurnoverDiff": home_to_loss,
            "awayWinWithNegativeTurnoverDiff": away_to_loss,
            "homeLossWithYardageAdvantage": home_yard_loss,
            "awayLossWithYardageAdvantage": away_yard_loss,
            "missingValueReasons": {
                key: f"В проверенном протоколе игры {game_id} нет этого показателя."
                for key, value in (("homeTurnoverDiff", home_to), ("awayTurnoverDiff", away_to),
                                   ("homeTotalYards", home_yards), ("awayTotalYards", away_yards))
                if value is None
            },
        }
        report_games.append(item)

        for side, team, opponent, score_for, score_against, own_to, own_yards, opp_yards, outcome in (
            ("home", home, away, home_score, away_score, home_to, home_yards, away_yards, home_result),
            ("away", away, home, away_score, home_score, away_to, away_yards, home_yards, away_result),
        ):
            team_row = teams[team]
            if outcome == "tie":
                team_row["record"]["ties"] += 1
            else:
                team_row["record"]["wins" if outcome == "win" else "losses"] += 1
            team_row["games"].append({
                "id": f"game:{game_id}:{side}",
                "gameId": game_id,
                "weekIndex": int(game["weekIndex"]),
                "opponent": opponent,
                "side": side,
                "result": outcome,
                "pointsFor": score_for,
                "pointsAgainst": score_against,
                "pointMargin": score_for - score_against,
                "turnoverDiff": own_to,
                "totalYards": own_yards,
                "opponentTotalYards": opp_yards,
                "closeWithin3": close3,
                "closeWithin8": close8,
                "winWithNegativeTurnoverDiff": home_to_loss if side == "home" else away_to_loss,
                "lossWithYardageAdvantage": home_yard_loss if side == "home" else away_yard_loss,
                "sampleSize": 1,
                "missingValueReasons": {
                    key: f"В проверенном протоколе игры {game_id} нет этого показателя."
                    for key, value in (("turnoverDiff", own_to), ("totalYards", own_yards),
                                       ("opponentTotalYards", opp_yards))
                    if value is None
                },
            })

    rows = []
    for team in teams.values():
        count = len(team["games"])
        record = team["record"]
        actual = record["wins"] + 0.5 * record["ties"]
        expected_pct = team["pythExpWinPct"]
        team["sampleSize"] = count
        team["actualWinEquivalents"] = actual
        team["expectedWinPct"] = expected_pct if count else None
        team["expectedWinCount"] = count * expected_pct if count else None
        team["luckIndex"] = actual - count * expected_pct if count else None
        team["missingValueReasons"] = {} if count else {"luckIndex": "Нет завершённых учитываемых игр."}
        team["closeGamesWithin3"] = sum(g["closeWithin3"] for g in team["games"])
        team["closeGamesWithin8"] = sum(g["closeWithin8"] for g in team["games"])
        team["winsWithNegativeTurnoverDiff"] = sum(g["winWithNegativeTurnoverDiff"] for g in team["games"])
        team["lossesWithYardageAdvantage"] = sum(g["lossWithYardageAdvantage"] for g in team["games"])
        team["games"].sort(key=lambda game: (game["weekIndex"], game["gameId"], game["side"]))
        rows.append(team)
    rows.sort(key=lambda row: (
        row["luckIndex"] is None,
        -(row["luckIndex"] or 0),
        row["team"].casefold(),
    ))
    report_games.sort(key=lambda game: (game["weekIndex"], game["gameId"]))
    return rows, report_games


def build_report(root: Path) -> dict:
    root = Path(root).resolve()
    metadata_path = root / "docs/data/import_metadata.json"
    context = CycleContext.from_file(metadata_path, root)
    build_manifest_path = root / "output/build_manifest.json"
    build_manifest = json.loads(build_manifest_path.read_text(encoding="utf-8"))
    if build_manifest.get("complete") is not True:
        raise ValueError("The current build manifest is not complete")
    if build_manifest.get("snapshotId") != context.snapshot_id:
        raise ValueError("The current build manifest belongs to another snapshot")
    expected_hash = build_manifest.get("artifacts", {}).get(RANKINGS_PATH)
    rankings_path = root / RANKINGS_PATH
    if not expected_hash or sha256(rankings_path) != expected_hash:
        raise ValueError("team_rankings_stats.csv is absent from or differs from the active build")

    with rankings_path.open(newline="", encoding="utf-8") as stream:
        ranking_rows = list(csv.DictReader(stream))
    if not ranking_rows or "pythExpWinPct" not in ranking_rows[0]:
        raise ValueError("The current team rankings do not contain pythExpWinPct")
    with (root / "MEGA_games.csv").open(newline="", encoding="utf-8") as stream:
        raw_games = list(csv.DictReader(stream))

    source = evidence_source(root)
    evidence_manifest, _, _, captures, _, _ = load_evidence(root, source, context.csv_season_index)
    rows, report_games = build_rows(ranking_rows, raw_games, captures, context.csv_season_index)

    teams_path = ASSET_DIR / "teams.json"
    team_assets = json.loads(teams_path.read_text(encoding="utf-8"))
    team_codes = {team["names"][0]: team["code"] for team in team_assets}
    for row in rows:
        code = team_codes.get(row["team"])
        if not code:
            raise ValueError(f"No local team logo mapping for {row['team']}")
        logo_path = teams_path.parent / "teams" / f"{code.lower()}.png"
        if not logo_path.is_file():
            raise ValueError(f"No local team logo for {row['team']}: {logo_path.name}")
        row["teamCode"] = code
        row["logo"] = f"assets/teams/{code.lower()}.png"

    scheduled_this_week = [
        game for game in raw_games
        if is_active_regular_season_game(game, context.csv_season_index)
        and int(game.get("weekIndex") or 0) == context.export_week_index
    ]
    completed_this_week = [game for game in scheduled_this_week if game.get("status", "").strip() in COMPLETE_STATUSES]
    force_win_count = sum(
        flag(game.get("home_fw", "False")) or flag(game.get("away_fw", "False"))
        for game in active_completed_games(raw_games, context.csv_season_index)
    )
    report = {
        "feature": "luck",
        "schemaVersion": SCHEMA_VERSION,
        "snapshotId": context.snapshot_id,
        "seasonIndex": context.csv_season_index,
        "weekIndex": context.export_week_index,
        "period": f"{context.edition}, сезон {context.display_season}, неделя {context.export_week_index + 1} (снимок по завершённым матчам)",
        "formula": "W + 0.5 × T − учтённые матчи × pythExpWinPct",
        "sampleSize": len(report_games),
        "presentationAssets": {
            "teamMap": "mega/experiments/assets/teams.json",
            "teamMapSha256": sha256(teams_path),
            "teamLogos": len(team_codes),
        },
        "weeklyCoverage": {
            "weekIndex": context.export_week_index,
            "scheduledGames": len(scheduled_this_week),
            "completedGames": len(completed_this_week),
            "complete": bool(scheduled_this_week) and len(completed_this_week) == len(scheduled_this_week),
        },
        "excludedForceWinGames": force_win_count,
        "sources": [
            {"path": "docs/data/import_metadata.json", "sha256": sha256(metadata_path)},
            {"path": "MEGA_games.csv", "sha256": sha256(root / "MEGA_games.csv")},
            {"path": "output/build_manifest.json", "sha256": sha256(build_manifest_path)},
            {"path": RANKINGS_PATH, "sha256": sha256(rankings_path), "field": "pythExpWinPct"},
            {"path": "data/performance_evidence/manifest.json", "sha256": sha256(root / "data/performance_evidence/manifest.json"),
             "bundleSha256": evidence_manifest.get("storage", {}).get("sha256")},
        ],
        "limitations": [
            "Luck Index — описательное отклонение от ожидаемого процента побед по набранным и пропущенным очкам; оно само по себе не доказывает везение или невезение.",
            "Порог ≤3 очков вложен в порог ≤8 очков; один матч может входить в оба счётчика.",
            "В текущей неделе учтены только завершённые игры; Force Win исключён для обеих команд.",
            "Показатели потерь и ярдов относятся к сохранённым протоколам игры и не объясняют причин результата.",
        ],
        "rows": rows,
        "games": report_games,
    }
    return report


def write_preview(report: dict, out: Path) -> None:
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    (out / "index.html").write_text(render_html(report), encoding="utf-8")
    asset_target = out / "assets"
    shutil.copytree(ASSET_DIR / "teams", asset_target / "teams", dirs_exist_ok=True)
    shutil.copy2(ASSET_DIR / "teams.json", asset_target / "teams.json")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."), help="repository worktree root")
    parser.add_argument("--out", type=Path, required=True, help="directory for index.html and report.json")
    args = parser.parse_args(argv)
    report = build_report(args.root)
    write_preview(report, args.out)
    print(f"Luck Index: {report['sampleSize']} игр, {len(report['rows'])} команд, snapshot {report['snapshotId']}")
    print(f"HTML: {(args.out / 'index.html').resolve()}")
    print(f"JSON: {(args.out / 'report.json').resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

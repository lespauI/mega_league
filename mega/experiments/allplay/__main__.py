"""Build a standalone All-Play report from the active league snapshot."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import shutil
from collections import defaultdict
from pathlib import Path
from typing import Any

from mega.experiments import ASSET_DIR
from mega.inputs.cycle import CycleContext, canonical_input_sha256
from mega.inputs.games import is_active_regular_season_game, is_force_win


FEATURE = "allplay"
SCHEMA_VERSION = 1
REGULAR_SEASON_WEEKS = 18
COMPLETED_STATUSES = {"2", "3", "4"}
DEFAULT_CLOSE_MARGIN = 7


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not reader.fieldnames or len(reader.fieldnames) != len(set(reader.fieldnames)):
            raise ValueError(f"CSV has a missing or duplicate header: {path}")
        rows = []
        for line_number, row in enumerate(reader, 2):
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f"Malformed CSV row at {path}:{line_number}")
            rows.append(row)
        return rows


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _completed(game: dict[str, Any]) -> bool:
    return str(game.get("status", "")).strip() in COMPLETED_STATUSES


def _side_score(game: dict[str, Any], team: str) -> int:
    if team == game["homeTeam"]:
        return int(game["homeScore"])
    if team == game["awayTeam"]:
        return int(game["awayScore"])
    raise ValueError(f"{team!r} is not a participant in game {game.get('id', '?')}")


def _record(home_score: int, away_score: int, *, home: bool) -> tuple[int, int, int]:
    own, other = (home_score, away_score) if home else (away_score, home_score)
    if own > other:
        return 1, 0, 0
    if own < other:
        return 0, 1, 0
    return 0, 0, 1


def _record_pct(wins: int, losses: int, ties: int) -> float | None:
    total = wins + losses + ties
    return (wins + 0.5 * ties) / total if total else None


def select_games(game_rows: list[dict[str, Any]], season_index: int) -> list[dict[str, Any]]:
    """Keep active regular-season schedule rows and validate completed scores."""
    games = []
    for row in game_rows:
        if not is_active_regular_season_game(row, season_index):
            continue
        week = int(row["weekIndex"])
        if week >= REGULAR_SEASON_WEEKS:
            continue
        status = row.get("status", "").strip()
        if status not in {"1", *COMPLETED_STATUSES}:
            raise ValueError(f"Game {row.get('id', '?')} has unsupported status {status!r}")
        game = dict(row)
        game["weekIndex"] = week
        if _completed(game):
            try:
                game["homeScore"] = int(row["homeScore"])
                game["awayScore"] = int(row["awayScore"])
            except (KeyError, ValueError) as exc:
                raise ValueError(f"Completed game {row.get('id', '?')} has an invalid score") from exc
        games.append(game)
    return games


def _team_game(game: dict[str, Any], team: str) -> dict[str, Any]:
    home = team == game["homeTeam"]
    score = int(game["homeScore"] if home else game["awayScore"])
    opponent = game["awayTeam"] if home else game["homeTeam"]
    opponent_score = int(game["awayScore"] if home else game["homeScore"])
    wins, losses, ties = _record(int(game["homeScore"]), int(game["awayScore"]), home=home)
    return {
        "gameId": str(game.get("id", "")),
        "opponent": opponent,
        "teamScore": score,
        "opponentScore": opponent_score,
        "realW": wins,
        "realL": losses,
        "realT": ties,
        "forceWin": is_force_win(game),
        "closeMargin": abs(score - opponent_score),
    }


def build_rows(
    team_names: list[str],
    games: list[dict[str, Any]],
    *,
    close_margin: int = DEFAULT_CLOSE_MARGIN,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Create team/week rows and week-level coverage from current schedule rows."""
    if close_margin < 0:
        raise ValueError("Close-game threshold must be zero or greater")
    if len(team_names) != len(set(team_names)):
        raise ValueError("Team export contains duplicate displayName values")

    by_week: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for game in games:
        week = int(game["weekIndex"])
        by_week[week].append(game)

    output_rows: list[dict[str, Any]] = []
    week_summaries: list[dict[str, Any]] = []
    for week in range(REGULAR_SEASON_WEEKS):
        scheduled = by_week.get(week, [])
        if not scheduled:
            continue
        finished = [game for game in scheduled if _completed(game)]
        pending_count = len(scheduled) - len(finished)
        week_status = "complete" if scheduled and not pending_count else ("pending" if not finished else "partial")

        appearances: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for game in finished:
            for name in (game["homeTeam"], game["awayTeam"]):
                appearances[name].append(game)

        # A duplicate team appearance makes all comparisons involving that score
        # ambiguous. Exclude that score once, which keeps the pair totals symmetric.
        duplicate_teams = {name for name, entries in appearances.items() if len(entries) != 1}
        score_entries: dict[str, dict[str, Any]] = {}
        for team, entries in appearances.items():
            if team not in duplicate_teams:
                score_entries[team] = _team_game(entries[0], team)

        # Keep official scores for the results page, but compare only played games.
        score_teams = [team for team, entry in score_entries.items() if not entry["forceWin"]]
        allplay: dict[str, list[int]] = {team: [0, 0, 0] for team in score_teams}
        for index, team in enumerate(score_teams):
            for other in score_teams[index + 1:]:
                own_score = score_entries[team]["teamScore"]
                other_score = score_entries[other]["teamScore"]
                if own_score > other_score:
                    allplay[team][0] += 1
                    allplay[other][1] += 1
                elif own_score < other_score:
                    allplay[team][1] += 1
                    allplay[other][0] += 1
                else:
                    allplay[team][2] += 1
                    allplay[other][2] += 1

        total_wins = sum(record[0] for record in allplay.values())
        total_losses = sum(record[1] for record in allplay.values())
        total_ties = sum(record[2] for record in allplay.values())
        if total_wins != total_losses or total_ties % 2:
            raise AssertionError(f"All-Play pair totals are not symmetric in week {week}")

        week_row_count = 0
        for team in team_names:
            team_schedule = [game for game in scheduled if team in (game["homeTeam"], game["awayTeam"])]
            entry = score_entries.get(team)
            is_duplicate = team in duplicate_teams
            force_excluded_default = bool(entry and entry["forceWin"])
            actual_w = entry["realW"] if entry else None
            actual_l = entry["realL"] if entry else None
            actual_t = entry["realT"] if entry else None
            all_w, all_l, all_t = allplay.get(team, (0, 0, 0))
            sample_size = len(allplay) - 1 if team in allplay else 0
            all_pct = _record_pct(all_w, all_l, all_t)
            actual_pct = _record_pct(actual_w or 0, actual_l or 0, actual_t or 0) if entry else None
            null_reasons: dict[str, str] = {}
            if is_duplicate:
                null_reasons["teamScore"] = "Для команды есть несколько завершённых матчей за неделю; сравнение неоднозначно."
                null_reasons["allPlay"] = "Команда исключена из парных сравнений из-за повторного матча."
                null_reasons["realResult"] = "Реальный результат неоднозначен из-за повторного матча."
            elif not entry:
                if team_schedule and any(not _completed(game) for game in team_schedule):
                    null_reasons["teamScore"] = "Матч команды за эту неделю ещё не завершён."
                elif not team_schedule:
                    null_reasons["teamScore"] = "У команды bye на этой неделе."
                else:
                    null_reasons["teamScore"] = "Нет завершённого счёта для команды."
                null_reasons["allPlay"] = "Для All-Play нужен счёт завершённого матча этой недели."
                null_reasons["realResult"] = "Нет завершённого результата матча."
            elif sample_size == 0:
                null_reasons["allPlay"] = "В этой выборке нет другой команды с завершённым матчем."
            if entry and force_excluded_default:
                null_reasons["excludedForceWin"] = "Обе команды с Force Win исключены из сравнений All-Play."

            close_margin_value = entry["closeMargin"] if entry else None
            row = {
                "id": f"week-{week:02d}:{team}",
                "weekIndex": week,
                "team": team,
                "teamScore": entry["teamScore"] if entry else None,
                "opponent": entry["opponent"] if entry else None,
                "opponentScore": entry["opponentScore"] if entry else None,
                "gameId": entry["gameId"] if entry else None,
                "forceWin": bool(entry and entry["forceWin"]),
                "closeMargin": close_margin_value,
                "closeEligible": bool(close_margin_value is not None and 0 < close_margin_value <= close_margin),
                "allPlayW": all_w if team in allplay else None,
                "allPlayL": all_l if team in allplay else None,
                "allPlayT": all_t if team in allplay else None,
                "allPlayWinPct": all_pct,
                "allPlaySampleSize": sample_size,
                "realW": actual_w,
                "realL": actual_l,
                "realT": actual_t,
                "realWinPct": actual_pct,
                "deviationWinPct": all_pct - actual_pct if all_pct is not None and actual_pct is not None else None,
                "nullReasons": null_reasons,
            }
            output_rows.append(row)
            week_row_count += 1

        week_summaries.append({
            "weekIndex": week,
            "status": week_status,
            "scheduledGames": len(scheduled),
            "completedGames": len(finished),
            "pendingGames": pending_count,
            "teamsWithScores": len(score_entries),
            "ambiguousTeams": sorted(duplicate_teams),
            "allPlayWinsTotal": total_wins,
            "allPlayLossesTotal": total_losses,
            "allPlayTiesTotal": total_ties,
            "rowCount": week_row_count,
        })

    return output_rows, week_summaries


def read_alternate_calendar(path: Path, season_index: int) -> dict[str, Any]:
    """Read an optional alternate schedule; scores always come from league games."""
    rows = _read_csv(path)
    if not rows:
        raise ValueError(f"Alternate calendar has no match rows: {path}")
    required = {"weekIndex", "homeTeam", "awayTeam"}
    missing = required - set(rows[0])
    if missing:
        raise ValueError(f"Alternate calendar is missing columns: {', '.join(sorted(missing))}")
    calendar_games = []
    for line, row in enumerate(rows, 2):
        try:
            if row.get("seasonIndex", "").strip() and int(row["seasonIndex"]) != season_index:
                continue
            week = int(row["weekIndex"])
        except (KeyError, ValueError) as exc:
            raise ValueError(f"Invalid seasonIndex or weekIndex on alternate calendar line {line}") from exc
        home, away = row["homeTeam"].strip(), row["awayTeam"].strip()
        if not 0 <= week < REGULAR_SEASON_WEEKS or not home or not away or home == away:
            raise ValueError(f"Invalid alternate matchup on line {line}")
        calendar_games.append({"weekIndex": week, "homeTeam": home, "awayTeam": away})
    return {
        "fileName": path.name,
        "sha256": _digest(path),
        "games": calendar_games,
    }


def build_report(root: Path, alternate_calendar: Path | None = None, *, close_margin: int = DEFAULT_CLOSE_MARGIN) -> dict[str, Any]:
    root = Path(root).resolve()
    metadata_path = root / "docs" / "data" / "import_metadata.json"
    context = CycleContext.from_file(metadata_path, root)
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    games_path = root / "MEGA_games.csv"
    teams_path = root / "MEGA_teams.csv"
    game_rows = _read_csv(games_path)
    team_rows = _read_csv(teams_path)
    teams = [row["displayName"].strip() for row in team_rows
             if row.get("seasonIndex", "").strip() == str(context.csv_season_index)]
    if not teams or any(not team for team in teams):
        raise ValueError("MEGA_teams.csv has no valid teams for the active season")

    games = select_games(game_rows, context.csv_season_index)
    rows, weeks = build_rows(teams, games, close_margin=close_margin)
    if not weeks:
        raise ValueError("No regular-season schedule exists in the active snapshot")
    target_week = context.completed_through_week - 1
    if target_week < 0:
        target_week = context.export_week_index
    if target_week not in {week["weekIndex"] for week in weeks}:
        target_week = max((week["weekIndex"] for week in weeks if week["completedGames"]), default=weeks[0]["weekIndex"])

    sources = []
    expected_hashes = {item["path"]: item.get("canonicalSha256") for item in metadata.get("inputs", [])}
    for path in (games_path, teams_path):
        relative = path.relative_to(root).as_posix()
        current_hash = canonical_input_sha256(path.read_bytes())
        expected = expected_hashes.get(relative)
        if not expected or current_hash != expected:
            raise ValueError(f"Input hash does not match active snapshot for {relative}")
        sources.append({"path": relative, "sha256": current_hash})

    calendar = read_alternate_calendar(Path(alternate_calendar), context.csv_season_index) if alternate_calendar else None
    if calendar:
        sources.append({"path": calendar["fileName"], "sha256": calendar["sha256"], "kind": "alternate-calendar"})

    return {
        "feature": FEATURE,
        "schemaVersion": SCHEMA_VERSION,
        "snapshotId": context.snapshot_id,
        "seasonIndex": context.csv_season_index,
        "weekIndex": target_week,
        "game": context.edition,
        "calendarYear": context.calendar_year,
        "closeMargin": close_margin,
        "sources": sources,
        "limitations": [
            "All-Play сравнивает набранные очки и не учитывает защиту соперника, силу расписания, площадку и тай-брейки.",
            "На незавершённой неделе выборка содержит только завершённые матчи; показатели предварительные и могут измениться.",
            "Force Win исключён по умолчанию для обеих команд. При включении возвращаются очки и фактический результат обеих команд такой игры.",
            f"Разворот близких игр — экспериментальный сценарий: результат матча меняется при разнице от 1 до {close_margin} очков; очки для All-Play остаются исходными.",
            "Bye и матчи без финального счёта не участвуют в парах и не считаются поражениями.",
            "Альтернативный календарь сравнивает пары по набранным очкам фактической соответствующей недели; он не моделирует повторное проведение матчей.",
        ],
        "weeks": weeks,
        "rows": rows,
        "alternateCalendar": calendar,
    }




def write_report(report: dict[str, Any], out_dir: Path) -> None:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    template = Path(__file__).with_name("template.html").read_text(encoding="utf-8")
    json_text = json.dumps(report, ensure_ascii=False, indent=2)
    (out_dir / "report.json").write_text(json_text + "\n", encoding="utf-8")
    team_data = json.loads((ASSET_DIR / "teams.json").read_text(encoding="utf-8"))
    if len(team_data) != 32:
        raise ValueError(f"Expected 32 local team marks, found {len(team_data)}")
    for team in team_data:
        logo = ASSET_DIR / "teams" / f"{team['code'].lower()}.png"
        if not logo.is_file():
            raise ValueError(f"Missing local team mark: {logo.name}")
    assets_out = out_dir / "assets"
    logos_out = assets_out / "teams"
    logos_out.mkdir(parents=True, exist_ok=True)
    for logo in (ASSET_DIR / "teams").glob("*.png"):
        shutil.copy2(logo, logos_out / logo.name)
    shutil.copy2(ASSET_DIR / "ASSET_SOURCES.txt", assets_out / "ASSET_SOURCES.txt")

    def script_json(value: Any) -> str:
        return (json.dumps(value, ensure_ascii=False, separators=(",", ":"))
                .replace("</", "<\\/").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029"))

    page = template.replace("__REPORT_JSON__", script_json(report))
    page = page.replace("__TEAMS_JSON__", script_json(team_data))
    (out_dir / "index.html").write_text(page, encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build the standalone MEGA All-Play report")
    parser.add_argument("--root", required=True, type=Path, help="Repository root")
    parser.add_argument("--out", required=True, type=Path, help="Report output directory")
    parser.add_argument("--calendar-csv", type=Path, help="Optional alternate calendar CSV")
    parser.add_argument("--close-margin", type=int, default=DEFAULT_CLOSE_MARGIN,
                        help="Default close-game reversal threshold in points (default: 7)")
    args = parser.parse_args(argv)
    report = build_report(args.root, args.calendar_csv, close_margin=args.close_margin)
    write_report(report, args.out)
    print(f"All-Play report written to {args.out.resolve()}")
    print(f"snapshot={report['snapshotId']} seasonIndex={report['seasonIndex']} weekIndex={report['weekIndex']}")
    print(f"weeks={len(report['weeks'])} team-week rows={len(report['rows'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

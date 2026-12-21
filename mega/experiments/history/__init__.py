"""Experimental, snapshot-safe history for league analytics."""

from __future__ import annotations

import base64
import csv
import hashlib
import json
import math
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from mega.experiments import ASSET_DIR
from mega.inputs.cycle import CycleContext
from mega.roster.history import MODEL_VERSION as ROSTER_MODEL_VERSION
from mega.inputs.elo import normalize_team_name
from mega.inputs.games import is_active_regular_season_game, is_force_win


FEATURE = "history"
SCHEMA_VERSION = 1
COMPLETED_STATUSES = {"2", "3", "4"}


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _read_csv(path: Path) -> list[dict[str, str]]:
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream, strict=True)
            if not reader.fieldnames:
                raise ValueError(f"CSV has no header: {path}")
            return list(reader)
    except (OSError, UnicodeDecodeError, csv.Error) as exc:
        raise ValueError(f"Cannot read CSV {path}: {exc}") from exc


def _number(value: Any, reason: str) -> tuple[int | float | None, str | None]:
    raw = "" if value is None else str(value).strip()
    if not raw:
        return None, reason
    try:
        result = float(raw)
    except (TypeError, ValueError):
        return None, reason
    if not math.isfinite(result):
        return None, reason
    if result.is_integer():
        return int(result), None
    return result, None


def _flag(value: Any) -> bool:
    return str(value or "").strip().lower() in {"true", "1"}


def _identity(edition: str, season: int, stage: int, week: int, snapshot_id: str) -> str:
    return f"{edition}|s{season}|stage{stage}|week{week}|{snapshot_id}"


def _verify_build_artifact(root: Path, manifest: dict, snapshot_id: str, relative: str) -> Path:
    if manifest.get("snapshotId") != snapshot_id or manifest.get("complete") is not True:
        raise ValueError("Build manifest is incomplete or belongs to a different source snapshot")
    expected = manifest.get("artifacts", {}).get(relative)
    path = root / relative
    if not expected or not path.is_file():
        raise ValueError(f"Generated source is not registered in the active build manifest: {relative}")
    actual = _sha256(path)
    if actual != expected:
        raise ValueError(f"Generated source hash mismatch for {relative}: expected {expected}, got {actual}")
    return path


def build_snapshot(root: str | Path) -> dict:
    """Build one version from the active, hash-validated league snapshot."""
    root = Path(root).resolve()
    metadata_path = root / "docs/data/import_metadata.json"
    context = CycleContext.from_file(metadata_path, root)
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    stage_index = int(metadata["exportStageIndex"])
    week_index = context.export_week_index
    if stage_index < 0:
        raise ValueError("Export stageIndex must be zero or greater")

    manifest_path = root / "docs/data/build_manifest.json"
    try:
        build_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot read generated build manifest: {exc}") from exc
    playoff_path = _verify_build_artifact(root, build_manifest, context.snapshot_id,
                                          "output/playoff_probabilities.json")
    roster_path = _verify_build_artifact(root, build_manifest, context.snapshot_id,
                                         "output/power_rankings_roster.csv")

    source_paths = {
        "teams": root / "MEGA_teams.csv",
        "players": root / "MEGA_players.csv",
        "elo": root / "mega_elo.csv",
        "games": root / "MEGA_games.csv",
    }
    # CycleContext checked the declared import files and their canonical hashes.
    for role, path in source_paths.items():
        if not path.is_file():
            raise ValueError(f"Required current input is missing: {path.name}")
        declared = next((item for item in metadata["inputs"] if item.get("path") == path.name), None)
        if declared is None:
            raise ValueError(f"Current input is not part of import metadata: {path.name}")

    teams_input = _read_csv(source_paths["teams"])
    players_input = _read_csv(source_paths["players"])
    elo_input = _read_csv(source_paths["elo"])
    games_input = _read_csv(source_paths["games"])
    roster_input = _read_csv(roster_path)
    try:
        forecast_input = json.loads(playoff_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot read playoff forecast: {exc}") from exc

    team_rows: list[dict[str, str]] = []
    by_team: dict[str, dict[str, str]] = {}
    for row in teams_input:
        if str(row.get("seasonIndex", "")).strip() != str(context.csv_season_index):
            continue
        if str(row.get("stageIndex", "")).strip() != str(stage_index):
            continue
        if str(row.get("weekIndex", "")).strip() != str(week_index):
            continue
        name = (row.get("displayName") or row.get("teamName") or "").strip()
        abbreviation = (row.get("abbrName") or "").strip()
        key = normalize_team_name(name)
        if not name or not abbreviation or not key:
            raise ValueError("Active team row is missing a display name or abbreviation")
        if abbreviation in {item.get("team_id") for item in by_team.values()} or key in by_team:
            raise ValueError(f"Duplicate active team in MEGA_teams.csv: {name}")
        team_rows.append(row)
        by_team[key] = {**row, "team_id": abbreviation, "display_name": name}
    if not team_rows:
        raise ValueError("No teams match the active season, stage, and week")

    elo_column = f"Week {context.elo_source_week}+"
    elo_by_team: dict[str, float] = {}
    for row in elo_input:
        name = (row.get("Team") or "").strip()
        if not name:
            continue
        value, reason = _number(row.get(elo_column), f"Missing or invalid {elo_column} in mega_elo.csv")
        if reason:
            raise ValueError(f"Invalid ELO for {name}: {reason}")
        key = normalize_team_name(name)
        if key in elo_by_team:
            raise ValueError(f"Duplicate ELO team: {name}")
        elo_by_team[key] = float(value)

    roster_by_team: dict[str, dict[str, str]] = {}
    for row in roster_input:
        key = normalize_team_name(row.get("team_name") or "")
        if not key:
            continue
        if key in roster_by_team:
            raise ValueError(f"Duplicate team in roster strength output: {row.get('team_name')}")
        roster_by_team[key] = row

    forecast_by_team: dict[str, dict] = {}
    if not isinstance(forecast_input, dict):
        raise ValueError("Playoff forecast must be a JSON object keyed by team name")
    for name, row in forecast_input.items():
        if isinstance(row, dict):
            forecast_by_team[normalize_team_name(name)] = row

    active_games = [
        row for row in games_input
        if is_active_regular_season_game(row, context.csv_season_index)
        and str(row.get("stageIndex", "")).strip() == str(stage_index)
        and str(row.get("weekIndex", "")).strip() == str(week_index)
    ]
    completed_games = [row for row in active_games if str(row.get("status", "")).strip() in COMPLETED_STATUSES]
    force_wins = sum(1 for row in completed_games if is_force_win(row))

    ratings_by_team: dict[str, list[dict]] = {key: [] for key in by_team}
    seen_player_ids: set[str] = set()
    for player in players_input:
        team_key = normalize_team_name(player.get("team") or "")
        player_id = (player.get("id") or "").strip()
        if team_key not in by_team or not player_id or _flag(player.get("isRetired")) or _flag(player.get("isFreeAgent")):
            continue
        if player_id in seen_player_ids:
            raise ValueError(f"Duplicate current player ID in team ratings: {player_id}")
        seen_player_ids.add(player_id)
        rating, rating_reason = _number(player.get("playerBestOvr"), "No playerBestOvr in current player export")
        scheme, scheme_reason = _number(player.get("playerSchemeOvr"), "No playerSchemeOvr in current player export")
        team_scheme, team_scheme_reason = _number(player.get("teamSchemeOvr"), "No teamSchemeOvr in current player export")
        ratings_by_team[team_key].append({
            "id": f"player:{player_id}",
            "playerId": player_id,
            "name": (player.get("fullName") or player.get("cleanName") or "Unknown player").strip(),
            "position": (player.get("position") or "").strip() or None,
            "bestOvr": rating,
            "schemeOvr": scheme,
            "teamSchemeOvr": team_scheme,
            "isActive": _flag(player.get("isActive")),
            "isOnIR": _flag(player.get("isOnIR")),
            "isOnPracticeSquad": _flag(player.get("isOnPracticeSquad")),
            "nullReasons": {key: value for key, value in {
                "bestOvr": rating_reason,
                "schemeOvr": scheme_reason,
                "teamSchemeOvr": team_scheme_reason,
            }.items() if value},
        })

    rows = []
    limitations = [
        "Снимок отражает состояние экспорта, а не время фактического изменения отдельных записей.",
        "Состав и рейтинги игроков фиксируются на текущую дату; прошлые составы не восстанавливаются.",
        "Официальные рекорды и прогнозы сохраняют Force Win по правилам источника. Протоколы и игровые показатели здесь не пересчитываются.",
    ]
    if len(completed_games) < len(active_games):
        limitations.append("Неделя неполная: прогноз и текущие записи относятся к промежуточному состоянию.")
    for team in sorted(team_rows, key=lambda row: (row.get("displayName") or "")):
        name = (team.get("displayName") or team.get("teamName") or "").strip()
        abbreviation = (team.get("abbrName") or "").strip()
        key = normalize_team_name(name)
        forecast = forecast_by_team.get(key)
        roster = roster_by_team.get(key)
        null_reasons: dict[str, str] = {}
        elo = elo_by_team.get(key)
        if elo is None:
            null_reasons["elo"] = "Команда отсутствует в источнике ELO"
        if forecast is None:
            null_reasons["forecast"] = "Команда отсутствует в прогнозе этого снимка"
        if roster is None:
            null_reasons["roster"] = "Команда отсутствует в рейтинге силы состава этого снимка"

        record_keys = {"wins": "totalWins", "losses": "totalLosses", "ties": "totalTies"}
        record: dict[str, int | float | None] = {}
        for field, source_name in record_keys.items():
            record[field], reason = _number(team.get(source_name), f"Нет численного поля {source_name} в MEGA_teams.csv")
            if reason:
                null_reasons[f"record.{field}"] = reason
        sample_size = sum(value or 0 for value in record.values())
        record["winPct"], reason = _number(team.get("winPct"), "Нет численного поля winPct в MEGA_teams.csv")
        if reason:
            null_reasons["record.winPct"] = reason

        standing: dict[str, int | float | None] = {}
        for field in ("rank", "seed"):
            standing[field], value_reason = _number(team.get(field), f"Нет численного поля {field} в MEGA_teams.csv")
            if value_reason:
                null_reasons[f"standing.{field}"] = value_reason

        roster_values = {}
        for output_key, input_key in (
            ("overallScore", "overall_score"), ("overallRank", "overall_rank"),
            ("offPassScore", "off_pass_score"), ("offRunScore", "off_run_score"),
            ("defCoverScore", "def_cover_score"), ("defPassRushScore", "def_pass_rush_score"),
            ("defRunScore", "def_run_score"),
        ):
            roster_values[output_key], value_reason = _number(roster.get(input_key) if roster else None,
                                                               f"Нет поля {input_key} в рейтинге состава")
            if value_reason:
                null_reasons[f"roster.{output_key}"] = value_reason

        forecast_values = {}
        for output_key, input_key in (
            ("playoffProbability", "playoff_probability"),
            ("divisionWinProbability", "division_win_probability"),
            ("byeProbability", "bye_probability"),
        ):
            forecast_values[output_key], value_reason = _number(forecast.get(input_key) if forecast else None,
                                                                  f"Нет поля {input_key} в прогнозе")
            if value_reason:
                null_reasons[f"forecast.{output_key}"] = value_reason

        player_ratings = sorted(ratings_by_team[key], key=lambda item: (
            item["bestOvr"] is None, -(item["bestOvr"] or 0), item["name"].casefold(), item["playerId"]
        ))
        rows.append({
            "id": f"team:{abbreviation}",
            "teamId": abbreviation,
            "team": name,
            "conference": (team.get("conferenceName") or "").strip() or None,
            "division": (team.get("divName") or team.get("divisionName") or "").strip() or None,
            "record": record,
            "standing": standing,
            "sampleSize": sample_size,
            "elo": elo,
            "rosterStrength": roster_values,
            "forecast": forecast_values,
            "playerRatings": player_ratings,
            "playerRatingCount": len(player_ratings),
            "nullReasons": null_reasons,
        })

    observed_at = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    complete = bool(active_games) and len(completed_games) == len(active_games)
    sources = [
        {"path": "docs/data/import_metadata.json", "sha256": _sha256(metadata_path)},
        *[{"path": path.relative_to(root).as_posix(), "sha256": _sha256(path)} for path in source_paths.values()],
        {"path": "docs/data/build_manifest.json", "sha256": _sha256(manifest_path)},
        {"path": "output/playoff_probabilities.json", "sha256": _sha256(playoff_path)},
        {"path": "output/power_rankings_roster.csv", "sha256": _sha256(roster_path)},
    ]
    return {
        "feature": FEATURE,
        "schemaVersion": SCHEMA_VERSION,
        "rosterModelVersion": ROSTER_MODEL_VERSION,
        "snapshotId": context.snapshot_id,
        "edition": context.edition,
        "seasonIndex": context.csv_season_index,
        "seasonNumber": context.display_season,
        "calendarYear": context.calendar_year,
        "stageIndex": stage_index,
        "weekIndex": week_index,
        "historyKey": _identity(context.edition, context.display_season, stage_index, week_index, context.snapshot_id),
        "observedAt": observed_at,
        "weekCompleteness": {
            "scheduledGames": len(active_games),
            "completedGames": len(completed_games),
            "forceWinGames": force_wins,
            "complete": complete,
            "sampleSize": len(completed_games),
        },
        "sources": sources,
        "limitations": limitations,
        "rows": rows,
    }


def _same_facts(existing: dict, candidate: dict) -> bool:
    def facts(snapshot):
        # The enclosing build manifest also hashes unrelated pages and records the build time.
        sources = [s for s in snapshot["sources"] if s["path"] != "docs/data/build_manifest.json"]
        return {**snapshot, "observedAt": None, "sources": sources}
    return facts(existing) == facts(candidate)


def _read_snapshot(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot read history snapshot {path}: {exc}") from exc
    if value.get("feature") != FEATURE or value.get("schemaVersion") != SCHEMA_VERSION:
        raise ValueError(f"Unsupported history snapshot: {path}")
    return value


def store_snapshot(history_dir: str | Path, snapshot: dict) -> tuple[dict, bool]:
    """Create a snapshot without replacing an existing version with the same key."""
    base = Path(history_dir).expanduser().resolve()
    for label, component in (("edition", snapshot["edition"]), ("snapshotId", snapshot["snapshotId"])):
        if not isinstance(component, str) or not component or component in {".", ".."} \
                or Path(component).name != component or "/" in component or "\\" in component:
            raise ValueError(f"Unsafe {label} in snapshot identity")
    target_dir = (base / snapshot["edition"] / f"season-{snapshot['seasonNumber']:02d}"
                  / f"stage-{snapshot['stageIndex']:02d}" / f"week-{snapshot['weekIndex']:02d}")
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / f"{snapshot['snapshotId']}.snapshot.json"
    if target.exists():
        existing = _read_snapshot(target)
        if not _same_facts(existing, snapshot):
            raise ValueError(f"History conflict for {snapshot['historyKey']}; existing contents were preserved")
        return existing, False

    data = (json.dumps(snapshot, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")
    descriptor, temporary_name = tempfile.mkstemp(prefix=".history-", suffix=".tmp", dir=target_dir)
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        try:
            os.link(temporary, target)
        except FileExistsError:
            existing = _read_snapshot(target)
            if not _same_facts(existing, snapshot):
                raise ValueError(f"History conflict for {snapshot['historyKey']}; existing contents were preserved")
            return existing, False
        return snapshot, True
    finally:
        temporary.unlink(missing_ok=True)


def load_snapshots(history_dir: str | Path) -> list[dict]:
    base = Path(history_dir)
    if not base.exists():
        return []
    snapshots = [_read_snapshot(path) for path in sorted(base.rglob("*.snapshot.json"))]
    keys: set[str] = set()
    for snapshot in snapshots:
        key = snapshot.get("historyKey")
        if not key or key in keys:
            raise ValueError(f"Duplicate or missing history key in {base}")
        keys.add(key)
    return sorted(snapshots, key=lambda item: (
        item.get("edition", ""), item.get("seasonIndex", -1), item.get("stageIndex", -1),
        item.get("weekIndex", -1), item.get("observedAt", ""), item.get("snapshotId", ""),
    ))


def build_report(root: str | Path, out: str | Path, history_dir: str | Path | None = None) -> dict:
    snapshot = build_snapshot(root)
    created = False
    if history_dir is not None:
        snapshot, created = store_snapshot(history_dir, snapshot)
        versions = load_snapshots(history_dir)
    else:
        versions = []
    if not any(item.get("historyKey") == snapshot["historyKey"] for item in versions):
        versions.append(snapshot)
    versions.sort(key=lambda item: (
        item.get("edition", ""), item.get("seasonIndex", -1), item.get("stageIndex", -1),
        item.get("weekIndex", -1), item.get("observedAt", ""), item.get("snapshotId", ""),
    ))
    report = {**snapshot, "versions": versions, "savedNewVersion": created, "historyStored": history_dir is not None}
    out_dir = Path(out).expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    report_json = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    html = render_html(report)
    _atomic_write(out_dir / "report.json", report_json.encode("utf-8"))
    _atomic_write(out_dir / "index.html", html.encode("utf-8"))
    return report


def _atomic_write(path: Path, data: bytes) -> None:
    descriptor, temporary_name = tempfile.mkstemp(prefix=f".{path.name}-", suffix=".tmp", dir=path.parent)
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def render_html(report: dict) -> str:
    payload = json.dumps(report, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    payload = payload.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    logos: dict[str, str] = {}
    asset_dir = ASSET_DIR / "teams"
    team_ids = {str(row.get("teamId", "")).lower() for row in report.get("rows", [])}
    for team_id in team_ids:
        path = asset_dir / f"{team_id}.png"
        if team_id and path.is_file():
            logos[team_id.upper()] = "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode("ascii")
    logo_payload = json.dumps(logos, separators=(",", ":"))
    template = r'''<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <link rel="icon" href="data:,">
  <title>История снимков · MEGA</title>
  <style>
    :root { color-scheme: light; --paper:#faf6ec; --ink:#171610; --red:#c91b23; --blue:#c9e3f6; --rule:#c9c1b4; --muted:#625e54; font-family:Arial,sans-serif; font-synthesis:none; text-rendering:optimizeLegibility; }
    * { box-sizing:border-box; }
    html { background:var(--paper); scroll-behavior:smooth; }
    body { margin:0; background:var(--paper); color:var(--ink); font:15px/1.45 Arial,sans-serif; }
    a { color:inherit; }
    button,input,select { font:inherit; }
    main { width:min(1352px,calc(100% - 64px)); margin:0 auto; padding:22px 0 56px; }
    .masthead { display:flex; align-items:center; gap:clamp(16px,3vw,42px); min-height:80px; border-bottom:5px solid var(--red); }
    .brand { display:flex; align-items:baseline; gap:20px; min-width:0; }
    .brand strong { font-family:"Arial Black",Arial,sans-serif; font-size:clamp(44px,5.2vw,70px); letter-spacing:-.09em; line-height:.9; }
    .brand span { padding:7px 12px; background:var(--red); color:#fff; font-weight:900; font-style:italic; white-space:nowrap; }
    .meta { display:flex; align-items:center; justify-content:flex-end; flex-wrap:wrap; gap:6px 12px; margin-left:auto; font-size:12px; font-weight:800; text-align:right; }
    .meta .snapshot { max-width:180px; overflow:hidden; color:var(--muted); font:10px/1.3 Arial,sans-serif; text-overflow:ellipsis; }
    .statusline { display:flex; justify-content:space-between; gap:12px; padding:12px 0 10px; border-bottom:1px solid var(--ink); font-size:12px; font-weight:800; }
    .statusline span:last-child { color:var(--muted); text-align:right; }
    .hero { display:grid; grid-template-columns:minmax(0,1.05fr) minmax(400px,.95fr); align-items:center; gap:32px; min-height:390px; padding:34px 0 30px; border-bottom:2px solid var(--ink); }
    .kicker { display:inline-block; padding:8px 16px; background:var(--red); color:white; font-size:12px; font-weight:900; font-style:italic; letter-spacing:.04em; transform:skew(-5deg); }
    h1,h2,h3,strong,.big-number { font-family:"Arial Black",Arial,sans-serif; letter-spacing:-.055em; }
    h1 { max-width:780px; margin:22px 0 10px; font-size:clamp(42px,5.1vw,74px); line-height:.98; }
    .lead { max-width:650px; margin:0; font-size:clamp(16px,1.5vw,20px); }
    .key-numbers { display:flex; align-items:end; flex-wrap:wrap; gap:25px; margin-top:27px; }
    .key-number { display:grid; gap:2px; }
    .key-number b { font-size:clamp(39px,5vw,66px); line-height:.95; }
    .key-number span { font-size:11px; font-weight:800; }
    .key-number.secondary b { font-size:35px; }
    .chart-panel { min-width:0; padding:15px 0 9px; border-top:5px solid var(--red); border-bottom:1px solid var(--ink); }
    .chart-head { display:flex; align-items:baseline; justify-content:space-between; gap:12px; margin-bottom:2px; }
    .chart-head h2 { margin:0; font-size:21px; }
    .chart-head b { font-size:clamp(26px,3vw,40px); white-space:nowrap; }
    .chart-head small { color:var(--muted); font-size:10px; font-weight:800; }
    #coverage-chart { display:block; width:100%; height:auto; overflow:visible; }
    #coverage-chart text { fill:var(--ink); font:13px Arial,sans-serif; }
    #coverage-chart .gridline { stroke:var(--rule); stroke-width:1; }
    #coverage-chart .trend { fill:none; stroke:var(--ink); stroke-width:4; }
    #coverage-chart .point { fill:var(--red); stroke:var(--paper); stroke-width:4; }
    #coverage-chart .axis { stroke:var(--ink); stroke-width:1.5; }
    .chart-note { min-height:18px; margin:0; color:var(--muted); font-size:10px; }
    .stat-strip { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); margin:0 0 34px; border-bottom:1px solid var(--ink); }
    .stat { min-width:0; padding:12px 18px 14px 0; border-top:1px solid var(--rule); }
    .stat b { display:block; font-size:26px; line-height:1.05; }
    .stat span { display:block; margin-top:3px; color:var(--muted); font-size:10px; font-weight:800; }
    section { margin:0 0 38px; padding-top:17px; border-top:5px solid var(--red); }
    .section-head { display:flex; justify-content:space-between; align-items:end; gap:18px; margin-bottom:15px; }
    .section-head h2 { margin:0 0 4px; font-size:clamp(24px,3vw,38px); line-height:1.04; }
    .section-head p { max-width:770px; margin:0; color:var(--muted); }
    label { display:block; margin-bottom:5px; font-size:10px; font-weight:900; letter-spacing:.05em; text-transform:uppercase; }
    input,select { min-height:40px; padding:7px 10px; border:1px solid var(--ink); border-radius:0; background:transparent; color:var(--ink); }
    input { width:min(100%,360px); }
    select { width:min(100%,100%); }
    input:focus-visible,select:focus-visible,button:focus-visible,a:focus-visible { outline:3px solid #145e9e; outline-offset:2px; }
    .controls { display:grid; grid-template-columns:1fr 1fr; gap:14px; margin:14px 0; }
    .table-wrap { width:100%; overflow:auto; border-top:1px solid var(--ink); border-bottom:1px solid var(--ink); }
    table { width:100%; min-width:900px; border-collapse:collapse; }
    th,td { padding:10px 9px; border-bottom:1px solid var(--rule); text-align:left; vertical-align:middle; white-space:nowrap; }
    th { color:var(--muted); font-size:9px; letter-spacing:.045em; text-transform:uppercase; }
    td { font-size:12px; }
    tbody tr:hover { background:#eee8dc; }
    tbody tr:last-child td { border-bottom:0; }
    .num { font-variant-numeric:tabular-nums; }
    .team-cell { display:flex; align-items:center; gap:8px; }
    .team-badge { display:inline-grid; flex:0 0 auto; width:32px; height:32px; place-items:center; padding:3px; border:1px solid var(--rule); background:#fffdf7; }
    .team-badge img { display:block; width:100%; height:100%; object-fit:contain; }
    .team-copy { display:grid; gap:1px; font-weight:900; }
    .team-copy small { color:var(--muted); font-size:9px; font-weight:700; }
    .delta-good { padding:2px 4px; background:var(--blue); color:#145e9e; font-weight:900; }
    .delta-bad { padding:2px 4px; background:#f9c9c4; color:var(--red); font-weight:900; }
    .delta-neutral,.muted { color:var(--muted); }
    .footnote { margin:9px 0 0; color:var(--muted); font-size:11px; }
    .empty { padding:14px 0; border-bottom:1px solid var(--rule); color:var(--muted); }
    .versions { display:grid; }
    .version { display:grid; grid-template-columns:64px minmax(0,1fr) minmax(150px,auto); align-items:center; gap:15px; padding:12px 0; border-bottom:1px solid var(--rule); }
    .version-index { color:var(--red); font-family:"Arial Black",Arial,sans-serif; font-size:26px; }
    .version-copy { display:grid; gap:4px; }
    .version-copy b { font-size:14px; }
    .version-copy small { color:var(--muted); }
    code { overflow-wrap:anywhere; color:var(--muted); font:10px/1.4 Arial,sans-serif; }
    .method-grid { display:grid; grid-template-columns:1fr 1fr; gap:26px; }
    .method-grid h3 { margin:2px 0 7px; font-size:16px; }
    .method-grid p,.method-grid li { color:#49473e; font-size:12px; }
    .method-grid ul { margin:6px 0 0; padding-left:18px; }
    .source-table { margin-top:16px; }
    .source-table table { min-width:680px; }
    .skip { position:absolute; top:-999px; left:12px; z-index:5; padding:10px; background:var(--paper); }
    .skip:focus { top:10px; }
    @media(max-width:850px) {
      main { width:min(100% - 34px,700px); padding-top:13px; }
      .masthead { flex-wrap:wrap; gap:8px 14px; min-height:0; padding-bottom:10px; }
      .brand { gap:12px; }.brand strong { font-size:52px; }
      .meta { width:100%; justify-content:flex-start; margin-left:0; text-align:left; }
      .meta .snapshot { max-width:100%; }
      .statusline { font-size:10px; }
      .hero { display:block; min-height:0; padding:23px 0; }
      h1 { margin:18px 0 10px; font-size:clamp(39px,9vw,62px); }
      .lead { font-size:15px; }
      .key-numbers { gap:18px; margin:18px 0 25px; }
      .key-number b { font-size:48px; }.key-number.secondary b { font-size:29px; }
      .chart-panel { padding-top:10px; }
      .chart-head h2 { font-size:18px; }
      .stat-strip { grid-template-columns:repeat(2,minmax(0,1fr)); margin-bottom:27px; }
      .stat { padding:10px 8px 11px 0; }.stat b { font-size:23px; }
      .section-head { display:block; }
      .section-head p { font-size:13px; }
      section { margin-bottom:29px; }
      .controls,.method-grid { grid-template-columns:1fr; gap:10px; }
      .version { grid-template-columns:45px minmax(0,1fr); gap:8px; }
      .version>code { grid-column:2; }
    }
    @media(max-width:430px) {
      main { width:calc(100% - 28px); }
      .brand { width:100%; justify-content:space-between; }.brand strong { font-size:43px; }
      .brand span { padding:6px 9px; font-size:11px; }
      .meta { gap:4px 8px; font-size:10px; }
      .statusline { align-items:flex-start; font-size:9px; }
      h1 { font-size:10vw; }
      .chart-head { align-items:flex-start; flex-direction:column; gap:0; }
      .chart-head b { font-size:29px; }
      #coverage-chart text { font-size:15px; }
      .stat b { font-size:20px; }
      section { padding-top:12px; }
      .section-head h2 { font-size:25px; }
      input,select { width:100%; }
    }
    @media(prefers-reduced-motion:reduce) { html { scroll-behavior:auto; } }
  </style>
</head>
<body>
  <main>
    <a class="skip" href="#teams-title">Перейти к таблице команд</a>
    <header class="masthead">
      <div class="brand"><strong>MEGA</strong><span>ИСТОРИЯ СНИМКОВ</span></div>
      <div class="meta"><span id="season-meta"></span><span id="snapshot" class="snapshot"></span></div>
    </header>
    <div class="statusline"><span id="period"></span><span id="period-status"></span></div>
    <div class="hero">
      <div>
        <div class="kicker">КОНТРОЛЬНАЯ ВЕРСИЯ · ИСТОРИЯ</div>
        <h1 id="headline"></h1>
        <p id="hero-lead" class="lead"></p>
        <div class="key-numbers" id="key-numbers"></div>
      </div>
      <div class="chart-panel" aria-labelledby="chart-title">
      <div class="chart-head"><h2 id="chart-title">Покрытие версий по неделям</h2><b id="latest-coverage"></b></div>
        <svg id="coverage-chart" viewBox="0 0 1000 270" role="img" aria-label="Доля завершённых матчей недели по сохранённым версиям"></svg>
        <p id="chart-note" class="chart-note"></p>
      </div>
    </div>
    <div class="stat-strip" id="summary" aria-label="Краткая сводка"></div>
    <section aria-labelledby="teams-title">
      <div class="section-head"><div><h2 id="teams-title">Состояние команд</h2><p>Официальный рекорд, ELO, сила состава, место в лиге и прогноз. Это фактические поля текущего проверенного снимка.</p></div></div>
      <label for="team-filter">Фильтр команд</label>
      <input id="team-filter" type="search" placeholder="Название или аббревиатура" autocomplete="off">
      <div class="table-wrap" style="margin-top:12px"><table aria-label="Состояние команд"><thead><tr><th>Команда</th><th>Баланс</th><th>Игры</th><th>ELO</th><th>Посев</th><th>Сила состава</th><th>Место состава</th><th>Плей-офф</th><th>Рейтинги</th></tr></thead><tbody id="teams-body"></tbody></table></div>
      <p class="footnote">Сила состава — существующий overall_score. Рейтинги игроков привязаны к команде в текущем экспорте; ИК и тренировочный состав отмечены отдельно.</p>
    </section>
    <section aria-labelledby="player-ratings-title">
      <div class="section-head"><div><h2 id="player-ratings-title">Рейтинги игроков</h2><p>Поиск по имени, позиции или команде. Доступны OVR игрока, OVR схемы и OVR с учётом схемы команды.</p></div></div>
      <label for="players-filter">Команда или игрок</label>
      <input id="players-filter" type="search" placeholder="Команда, аббревиатура или имя игрока" autocomplete="off">
      <div class="table-wrap" style="margin-top:12px"><table aria-label="Рейтинги игроков"><thead><tr><th>Команда</th><th>Игрок</th><th>Позиция</th><th>OVR игрока</th><th>OVR схемы</th><th>OVR команды</th><th>Статус</th></tr></thead><tbody id="players-body"></tbody></table></div>
    </section>
    <section aria-labelledby="compare-title">
      <div class="section-head"><div><h2 id="compare-title">Сравнение версий</h2><p>Дельта — B минус A. Голубой показывает благоприятное изменение с учётом смысла метрики; красный — обратное.</p></div></div>
      <div class="controls"><div><label for="version-a">Версия A</label><select id="version-a"></select></div><div><label for="version-b">Версия B</label><select id="version-b"></select></div></div>
      <div id="comparison"></div>
    </section>
    <section aria-labelledby="versions-title"><div class="section-head"><div><h2 id="versions-title">Хронология снимков</h2><p>Каждая версия записывается только явной командой; повтор того же ключа не создаёт дубликат.</p></div></div><div class="versions" id="versions"></div></section>
    <section aria-labelledby="method-title">
      <div class="section-head"><div><h2 id="method-title">Как читать историю</h2><p>В каждой версии лежат значения, доступные на момент её сохранения. Показатели не пересчитываются по будущим результатам.</p></div></div>
      <div class="method-grid">
        <div><h3>Источники и расчёт</h3><ul><li>Сезон, неделя и snapshotId проверяются по import_metadata.json.</li><li>Состояние прогноза и силы состава берётся из артефактов текущего build manifest после проверки SHA-256.</li><li>Официальный рекорд и посев включают Force Win; число сыгранных матчей недели показано отдельно.</li><li>ELO берётся из объявленной в метаданных недели источника. Сила состава — поле overall_score без изменения формулы.</li><li>Дельты — прямое B − A. Уменьшение посева и места состава считается улучшением; рост побед, ELO, силы и вероятности выхода — улучшением.</li></ul></div>
        <div><h3>Покрытие и ограничения</h3><ul><li>История начинается с момента запуска модуля; снимки до этой даты не восстанавливаются.</li><li>Состав и рейтинги игроков фиксируются на текущую дату, прошлые составы не реконструируются.</li><li>Частичная неделя остаётся предварительной. Пустое значение выводится как «—» и не подменяется нулём.</li><li>История хранится по изданию, сезону, стадии, неделе и snapshotId. Повторный запуск проверяет содержимое, конфликт не перезаписывает существующую версию.</li><li>У таблиц есть горизонтальная прокрутка на узком экране; поиск работает по команде и игроку.</li></ul></div>
      </div>
    </section>
    <section aria-labelledby="sources-title"><div class="section-head"><div><h2 id="sources-title">Источники и ограничения снимка</h2><p>Контекст именно этой выгрузки и хеши входных файлов.</p></div></div><ul id="limitations"></ul><div class="table-wrap source-table"><table aria-label="Источники данных"><thead><tr><th>Файл</th><th>SHA-256</th></tr></thead><tbody id="sources"></tbody></table></div></section>
  </main>
  <script>
    const REPORT = __REPORT__;
    const LOGOS = __LOGOS__;
    const el = (tag, text, className) => { const node = document.createElement(tag); if (text !== undefined && text !== null) node.textContent = text; if (className) node.className = className; return node; };
    const fmt = (value, digits = 1) => value === null || value === undefined ? '—' : Number(value).toLocaleString('ru-RU', { maximumFractionDigits: digits });
    const versionLabel = version => `${version.edition} · сезон ${version.seasonNumber} · стадия ${version.stageIndex} · неделя ${version.weekIndex + 1} · ${version.snapshotId} · ${version.observedAt}`;
    const versions = REPORT.versions || [];
    const completeness = REPORT.weekCompleteness || {};
    document.getElementById('season-meta').textContent = `MADDEN 27 · СЕЗОН ${REPORT.seasonNumber}`;
    document.getElementById('period').textContent = `СЕЗОН ${REPORT.seasonNumber}  /  НЕДЕЛЯ ${REPORT.weekIndex + 1}  /  СТАДИЯ ${REPORT.stageIndex}`;
    document.getElementById('period-status').textContent = `${REPORT.observedAt} · ${REPORT.rows.length} команд`;
    document.getElementById('snapshot').textContent = `snapshotId ${REPORT.snapshotId}`;
    const ratio = completeness.scheduledGames ? completeness.completedGames / completeness.scheduledGames : null;
    const completed = completeness.completedGames || 0;
    const scheduled = completeness.scheduledGames || 0;
    document.getElementById('headline').textContent = ratio === null ? 'Покрытие недели не определено' : ratio >= 1 ? 'Неделя отражена целиком' : `${fmt(completed, 0)} из ${fmt(scheduled, 0)} матчей недели завершены`;
    document.getElementById('hero-lead').textContent = versions.length < 2
      ? (REPORT.historyStored ? 'Сохранена первая версия. Она фиксирует текущие записи команд, прогноз, ELO и состав; сравнение с прошлым снимком появится после следующего сохранения.' : 'Это текущая версия предпросмотра. Она фиксирует записи команд, прогноз, ELO и состав; для записи истории запусти модуль с --history-dir.')
      : `Сохранено версий: ${fmt(versions.length, 0)}. Линия показывает долю завершённых матчей в каждом снимке; она не восстанавливает более ранние состояния.`;
    document.getElementById('latest-coverage').textContent = scheduled ? `${fmt(completed, 0)} / ${fmt(scheduled, 0)}` : 'нет игр';
    document.getElementById('chart-note').textContent = versions.length === 1
      ? (REPORT.historyStored ? 'Одна сохранённая точка: исторической динамики пока нет.' : 'Одна точка предпросмотра: для постоянного хранения нужен --history-dir.')
      : 'Точки расположены по времени сохранения. Частичная неделя может измениться в следующей версии.';
    const chart = document.getElementById('coverage-chart');
    const chartPoints = versions.map((version, index) => {
      const count = version.weekCompleteness || {};
      const pct = count.scheduledGames ? 100 * count.completedGames / count.scheduledGames : 0;
      const x = versions.length === 1 ? 500 : 90 + index * 820 / (versions.length - 1);
      const y = 206 - pct * 1.55;
      return { x, y, pct, week: version.weekIndex + 1 };
    });
    const pathData = chartPoints.map((point, index) => `${index ? 'L' : 'M'}${point.x},${point.y}`).join(' ');
    chart.innerHTML = `<line class="gridline" x1="90" y1="51" x2="910" y2="51"/><line class="gridline" x1="90" y1="128" x2="910" y2="128"/><line class="gridline" x1="90" y1="206" x2="910" y2="206"/><line class="axis" x1="90" y1="51" x2="90" y2="206"/><line class="axis" x1="90" y1="206" x2="910" y2="206"/><text x="70" y="56" text-anchor="end">100%</text><text x="70" y="133" text-anchor="end">50%</text><text x="70" y="211" text-anchor="end">0%</text>${chartPoints.length > 1 ? `<path class="trend" d="${pathData}"/>` : ''}${chartPoints.map(point => `<circle class="point" cx="${point.x}" cy="${point.y}" r="10"/><text x="${point.x}" y="${Math.max(28, point.y - 17)}" text-anchor="middle" font-weight="700">${fmt(point.pct, 0)}%</text><text x="${point.x}" y="237" text-anchor="middle">нед. ${point.week}</text>`).join('')}`;
    const logo = (id, name) => {
      const badge = el('span', undefined, 'team-badge');
      const src = LOGOS[String(id || '').toUpperCase()];
      if (src) { const image = el('img'); image.src = src; image.alt = ''; image.width = 32; image.height = 32; badge.append(image); }
      else badge.textContent = String(id || name || '?').slice(0, 3);
      return badge;
    };
    const teamCell = (id, name) => {
      const cell = el('div', undefined, 'team-cell'); cell.append(logo(id, name));
      const copy = el('span', undefined, 'team-copy'); copy.append(el('span', name), el('small', id)); cell.append(copy); return cell;
    };
    const summary = document.getElementById('summary');
    [[REPORT.rows.length, 'команд в текущем снимке'], [scheduled ? `${fmt(completed, 0)} / ${fmt(scheduled, 0)}` : '—', 'завершено матчей недели'], [fmt(completeness.forceWinGames || 0, 0), 'Force Win на неделе'], [fmt(versions.length, 0), REPORT.historyStored ? 'версий в истории' : 'снимок в отчёте']].forEach(([value, label]) => { const item = el('div', undefined, 'stat'); item.append(el('b', String(value)), el('span', label)); summary.append(item); });
    const teamBody = document.getElementById('teams-body');
    function renderTeams() {{
      teamBody.replaceChildren();
      const query = document.getElementById('team-filter').value.trim().toLocaleLowerCase('ru');
      const filtered = REPORT.rows.filter(row => `${row.team} ${row.teamId}`.toLocaleLowerCase('ru').includes(query));
      for (const row of filtered) {
        const tr = el('tr');
        const club = el('td'); club.append(teamCell(row.teamId, row.team)); tr.append(club);
        const values = [`${fmt(row.record.wins, 0)}–${fmt(row.record.losses, 0)}–${fmt(row.record.ties, 0)}`, row.sampleSize, fmt(row.elo, 1), fmt(row.standing.seed, 0), fmt(row.rosterStrength.overallScore, 1), fmt(row.rosterStrength.overallRank, 0), row.forecast.playoffProbability === null ? '—' : fmt(row.forecast.playoffProbability, 1) + '%', row.playerRatingCount];
        values.forEach(value => tr.append(el('td', String(value), 'num')));
        teamBody.append(tr);
      }
      if (!filtered.length) { const tr = el('tr'); tr.append(el('td', 'Совпадений нет')); teamBody.append(tr); }
    }
    document.getElementById('team-filter').addEventListener('input', renderTeams);
    renderTeams();
    const playersBody = document.getElementById('players-body');
    function renderPlayerRatings() {{
      playersBody.replaceChildren();
      const query = document.getElementById('players-filter').value.trim().toLocaleLowerCase('ru');
      if (!query) { const tr = el('tr'); tr.append(el('td', 'Введите команду или имя игрока, чтобы открыть рейтинги.')); playersBody.append(tr); return; }
      let count = 0;
      for (const team of REPORT.rows) {
        const teamMatches = `${team.team} ${team.teamId}`.toLocaleLowerCase('ru').includes(query);
        for (const player of team.playerRatings) {
          if (!teamMatches && !`${player.name} ${player.position || ''}`.toLocaleLowerCase('ru').includes(query)) continue;
          const flags = [player.isActive ? 'В активном составе' : 'Неактивен', player.isOnIR ? 'ИК' : null,
            player.isOnPracticeSquad ? 'Тренировочный состав' : null].filter(Boolean).join(' · ');
          const tr = el('tr');
          const club = el('td'); club.append(teamCell(team.teamId, team.team)); tr.append(club);
          [player.name, player.position || '—', fmt(player.bestOvr, 0), fmt(player.schemeOvr, 0), fmt(player.teamSchemeOvr, 0), flags].forEach(value => tr.append(el('td', String(value))));
          playersBody.append(tr); count++;
        }
      }
      if (!count) { const tr = el('tr'); tr.append(el('td', 'Игроков по запросу нет.')); playersBody.append(tr); }
    }
    document.getElementById('players-filter').addEventListener('input', renderPlayerRatings);
    renderPlayerRatings();
    const selectA = document.getElementById('version-a');
    const selectB = document.getElementById('version-b');
    for (const version of versions) {
      for (const select of [selectA, selectB]) { const option = el('option', versionLabel(version)); option.value = version.historyKey; select.append(option); }
    }
    if (versions.length > 1) { selectA.value = versions[versions.length - 2].historyKey; selectB.value = versions[versions.length - 1].historyKey; }
    const metricDefs = [
      ['wins', 'Победы', row => row.record.wins, true], ['losses', 'Поражения', row => row.record.losses, false], ['ties', 'Ничьи', row => row.record.ties, null],
      ['winPct', 'Win%', row => row.record.winPct, true], ['seed', 'Посев', row => row.standing.seed, false],
      ['elo', 'ELO', row => row.elo, true], ['roster', 'Сила состава', row => row.rosterStrength.overallScore, true],
      ['rosterRank', 'Место состава', row => row.rosterStrength.overallRank, false],
      ['playoff', 'Шанс плей-офф, %', row => row.forecast.playoffProbability, true],
    ];
    const comparison = document.getElementById('comparison');
    function renderComparison() {{
      comparison.replaceChildren();
      const a = versions.find(version => version.historyKey === selectA.value);
      const b = versions.find(version => version.historyKey === selectB.value);
      if (!a || !b || versions.length < 2 || a.historyKey === b.historyKey) { comparison.append(el('div', 'Для дельты нужны два разных сохранённых снимка. Следующая версия появится после явного сохранения с новым snapshotId.', 'empty')); return; }
      const aRows = new Map(a.rows.map(row => [row.teamId, row]));
      const bRows = new Map(b.rows.map(row => [row.teamId, row]));
      const ids = [...new Set([...aRows.keys(), ...bRows.keys()])].sort();
      const query = document.getElementById('team-filter').value.trim().toLocaleLowerCase('ru');
      const table = el('table'); table.setAttribute('aria-label', 'Сравнение версий');
      const head = el('thead'); const heading = el('tr');
      ['Команда', ...metricDefs.map(item => item[1] + ' · A → B / Δ')].forEach(value => heading.append(el('th', value)));
      head.append(heading); table.append(head);
      const body = el('tbody');
      for (const id of ids) {
        const left = aRows.get(id); const right = bRows.get(id); const row = left || right;
        if (!`${row.team} ${id}`.toLocaleLowerCase('ru').includes(query)) continue;
        const tr = el('tr'); const club = el('td'); club.append(teamCell(id, row.team)); tr.append(club);
        for (const [, , getter, higherBetter] of metricDefs) {
          const x = left ? getter(left) : null; const y = right ? getter(right) : null;
          if (x === null || x === undefined || y === null || y === undefined) { tr.append(el('td', '—', 'muted')); continue; }
          const delta = Number(y) - Number(x); const sign = delta > 0 ? '+' : '';
          const cell = el('td', `${fmt(x, 2)} → ${fmt(y, 2)} / ${sign}${fmt(delta, 2)}`, 'num');
          if (higherBetter === null || delta === 0) cell.classList.add('delta-neutral');
          else if ((delta > 0) === higherBetter) cell.classList.add('delta-good'); else cell.classList.add('delta-bad');
          tr.append(cell);
        }
        body.append(tr);
      }
      table.append(body); const wrap = el('div', undefined, 'table-wrap'); wrap.append(table); comparison.append(wrap);
      comparison.append(el('p', versionLabel(a) + '  →  ' + versionLabel(b), 'footnote'));
      const ratingRows = [];
      for (const id of ids) {
        const left = aRows.get(id); const right = bRows.get(id);
        const leftRatings = new Map((left?.playerRatings || []).map(player => [player.playerId, player]));
        const rightRatings = new Map((right?.playerRatings || []).map(player => [player.playerId, player]));
        for (const playerId of new Set([...leftRatings.keys(), ...rightRatings.keys()])) {
          const before = leftRatings.get(playerId); const after = rightRatings.get(playerId); const player = after || before;
          if (!`${(right || left).team} ${id} ${player.name} ${player.position || ''}`.toLocaleLowerCase('ru').includes(query)) continue;
          const changed = !before || !after || ['bestOvr', 'schemeOvr', 'teamSchemeOvr'].some(key => before[key] !== after[key]);
          if (changed) ratingRows.push({ team: (right || left).team, id, player, before, after });
        }
      }
      const ratingSection = el('details'); ratingSection.open = true; ratingSection.style.marginTop = '14px';
      ratingSection.append(el('summary', 'Изменения рейтингов игроков'));
      if (!ratingRows.length) { ratingSection.append(el('div', 'Изменений OVR и переходов между сохранёнными версиями нет.', 'empty')); }
      else {
        const ratingTable = el('table'); ratingTable.setAttribute('aria-label', 'Изменения рейтингов игроков');
        const ratingHead = el('thead'); const ratingHeading = el('tr');
        ['Команда', 'Игрок', 'OVR игрока · A → B', 'OVR схемы · A → B', 'OVR команды · A → B', 'Статус'].forEach(value => ratingHeading.append(el('th', value)));
        ratingHead.append(ratingHeading); ratingTable.append(ratingHead); const ratingBody = el('tbody');
        for (const item of ratingRows) {
          const ratingCell = key => `${fmt(item.before?.[key], 0)} → ${fmt(item.after?.[key], 0)}`;
          const state = !item.before ? 'Новый в снимке B' : !item.after ? 'Нет в снимке B' : 'Рейтинг изменился';
          const tr = el('tr');
          const club = el('td'); club.append(teamCell(item.id, item.team)); tr.append(club);
          [`${item.player.name}${item.player.position ? ' · ' + item.player.position : ''}`, ratingCell('bestOvr'), ratingCell('schemeOvr'), ratingCell('teamSchemeOvr'), state].forEach(value => tr.append(el('td', value)));
          ratingBody.append(tr);
        }
        ratingTable.append(ratingBody); const ratingWrap = el('div', undefined, 'table-wrap'); ratingWrap.append(ratingTable); ratingSection.append(ratingWrap);
      }
      comparison.append(ratingSection);
    }
    selectA.addEventListener('change', renderComparison); selectB.addEventListener('change', renderComparison);
    document.getElementById('team-filter').addEventListener('input', renderComparison);
    renderComparison();
    const versionList = document.getElementById('versions');
    if (!versions.length) versionList.append(el('div', 'Сохранённых версий пока нет.', 'empty'));
    for (const [index, version] of [...versions].reverse().entries()) {
      const item = el('div', undefined, 'version'); item.append(el('span', String(versions.length - index).padStart(2, '0'), 'version-index'));
      const copy = el('div', undefined, 'version-copy'); copy.append(el('b', `Неделя ${version.weekIndex + 1} · стадия ${version.stageIndex} · ${version.observedAt}`), el('small', `${version.edition} · сезон ${version.seasonNumber} · ${version.snapshotId}`)); item.append(copy);
      item.append(el('code', `${version.weekCompleteness.completedGames} / ${version.weekCompleteness.scheduledGames} матчей недели · ${REPORT.historyStored ? 'сохранено' : 'только предпросмотр'}`)); versionList.append(item);
    }
    const limitations = document.getElementById('limitations');
    for (const text of REPORT.limitations) limitations.append(el('li', text));
    const sourceBody = document.getElementById('sources');
    for (const source of REPORT.sources) { const tr = el('tr'); tr.append(el('td', source.path), el('td', source.sha256, 'num')); sourceBody.append(tr); }
  </script>
</body>
</html>
'''
    template = template.replace("{{", "{").replace("}}", "}")
    return template.replace("__REPORT__", payload).replace("__LOGOS__", logo_payload)


__all__ = ["build_report", "build_snapshot", "load_snapshots", "render_html", "store_snapshot"]

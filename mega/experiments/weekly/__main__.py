"""Build a standalone, snapshot-bound weekly MEGA report."""

from __future__ import annotations

import argparse
import base64
import hashlib
import html
import json
import math
from pathlib import Path
from typing import Any

from mega.experiments import ASSET_DIR
from mega.inputs.csv import load_csv
from mega.inputs.cycle import CycleContext
from mega.inputs.evidence_bundle import evidence_source
from mega.inputs.games import flag, is_force_win, is_regular_season_game
from mega.stats.performance import load_evidence, resolve_stat_identities


COMPLETE_STATUSES = {"2", "3", "4"}
PLAYER_METRICS = (
    ("passYds", "Пасовые ярды", "пасовых ярдов"),
    ("rushYds", "Ярды на выносе", "ярдов на выносе"),
    ("recYds", "Ярды на приёме", "ярдов на приёме"),
    ("defSacks", "Сэки", "сэков"),
    ("defInts", "Перехваты", "перехватов"),
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def number(value: Any, *, field: str) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid numeric {field}: {value!r}") from exc
    if not math.isfinite(result):
        raise ValueError(f"Non-finite numeric {field}")
    return result


def as_int(value: Any, *, field: str) -> int:
    parsed = number(value, field=field)
    if not parsed.is_integer():
        raise ValueError(f"Expected integer {field}: {value!r}")
    return int(parsed)


def russian_count(value: float, singular: str, paucal: str, plural: str) -> str:
    if not value.is_integer():
        return paucal
    integer = int(value)
    remainder100 = integer % 100
    remainder10 = integer % 10
    if remainder100 not in range(11, 15) and remainder10 == 1:
        return singular
    if remainder100 not in range(11, 15) and remainder10 in {2, 3, 4}:
        return paucal
    return plural


def display_number(value: float) -> str:
    return f"{value:g}".replace(".", ",")


def player_unit(field: str, value: float) -> str:
    forms = {
        "passYds": ("ярд передачи", "ярда передачи", "ярдов передачи"),
        "rushYds": ("ярд на выносе", "ярда на выносе", "ярдов на выносе"),
        "recYds": ("ярд на приёме", "ярда на приёме", "ярдов на приёме"),
        "defSacks": ("сэк", "сэка", "сэков"),
        "defInts": ("перехват", "перехвата", "перехватов"),
    }
    return russian_count(value, *forms[field])


def _game_id(row: dict[str, Any]) -> str:
    return str(row.get("id", "")).strip()


def _completed(row: dict[str, Any]) -> bool:
    return str(row.get("status", "")).strip() in COMPLETE_STATUSES


def _score(row: dict[str, Any], field: str) -> int:
    return as_int(row.get(field), field=f"game {row.get('id')} {field}")


def _source_game(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "path": "MEGA_games.csv",
        "gameId": _game_id(row),
        "seasonIndex": as_int(row["seasonIndex"], field="seasonIndex"),
        "weekIndex": as_int(row["weekIndex"], field="weekIndex"),
    }


def _reject_json_constant(value: str) -> None:
    raise ValueError(f"Invalid JSON number {value}")


def _extra_reports(paths: list[Path], *, cycle: CycleContext, week_index: int) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    rows: list[dict[str, Any]] = []
    sources: list[dict[str, Any]] = []
    seen: set[Path] = set()
    for supplied_path in paths:
        path = supplied_path.expanduser().resolve()
        if path in seen:
            raise ValueError(f"The same additional report was supplied twice: {path}")
        seen.add(path)
        try:
            payload = json.loads(path.read_text(encoding="utf-8"), parse_constant=_reject_json_constant)
        except (OSError, ValueError) as exc:
            raise ValueError(f"Cannot read additional report {path}: {exc}") from exc
        if not isinstance(payload, dict):
            raise ValueError(f"Additional report {path} must contain a JSON object")
        if payload.get("schemaVersion") != 1:
            raise ValueError(f"Additional report {path} must use schemaVersion 1")
        if payload.get("snapshotId") != cycle.snapshot_id:
            raise ValueError(
                f"Additional report {path} has snapshotId {payload.get('snapshotId')!r}; "
                f"expected {cycle.snapshot_id!r}"
            )
        try:
            report_season = as_int(payload.get("seasonIndex"), field="report seasonIndex")
            report_week = as_int(payload.get("weekIndex"), field="report weekIndex")
        except ValueError as exc:
            raise ValueError(f"Additional report {path} has an invalid period: {exc}") from exc
        if report_season != cycle.csv_season_index or report_week != week_index:
            raise ValueError(
                f"Additional report {path} is for seasonIndex={report_season}, weekIndex={report_week}; "
                f"expected seasonIndex={cycle.csv_season_index}, weekIndex={week_index}"
            )
        feature = payload.get("feature")
        report_rows = payload.get("rows")
        if not isinstance(feature, str) or not feature.strip() or not isinstance(report_rows, list):
            raise ValueError(f"Additional report {path} must include a feature name and rows array")
        source_hash = sha256(path)
        source_record = {"path": path.name, "sha256": source_hash, "role": f"additional {feature} report"}
        sources.append(source_record)
        for index, raw in enumerate(report_rows):
            if not isinstance(raw, dict):
                raise ValueError(f"Additional report {path} row {index + 1} is not an object")
            title = next((str(raw[key]) for key in ("title", "label", "team", "teamName", "name") if raw.get(key)), None)
            if not title:
                title = f"{feature} · строка {index + 1}"
            summary = next((str(raw[key]) for key in ("summary", "text", "description", "insight") if raw.get(key)), None)
            if not summary:
                summary = json.dumps(raw, ensure_ascii=False, sort_keys=True)
            numeric_values = {
                key: value for key, value in raw.items()
                if key not in {"sampleSize", "n"} and isinstance(value, (int, float))
                and not isinstance(value, bool) and math.isfinite(value)
            }
            sample = raw.get("sampleSize", raw.get("n", 1))
            try:
                sample_size = max(0, as_int(sample, field="additional report sampleSize"))
            except ValueError:
                sample_size = 1
            rows.append({
                "id": f"extra:{feature}:{source_hash[:12]}:{raw.get('id', 'row')}:{index}",
                "kind": "extra",
                "title": f"{feature}: {title}",
                "summary": summary,
                "values": numeric_values,
                "sampleSize": sample_size,
                "source": {
                    "reportPath": path.name,
                    "reportFeature": feature,
                    "reportRowId": raw.get("id"),
                    "reportedSource": raw.get("source"),
                },
                "content": raw,
            })
    return rows, sources


def _score_candidates(games: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    points: list[dict[str, Any]] = []
    margins: list[dict[str, Any]] = []
    combined: list[dict[str, Any]] = []
    for game in games:
        home, away = _score(game, "homeScore"), _score(game, "awayScore")
        difference = abs(home - away)
        points.extend((
            {"value": home, "team": game["homeTeam"], "game": game},
            {"value": away, "team": game["awayTeam"], "game": game},
        ))
        winner = game["homeTeam"] if home > away else game["awayTeam"] if away > home else "Ничья"
        margins.append({"value": difference, "team": winner, "game": game})
        combined.append({"value": home + away, "team": f"{game['homeTeam']} — {game['awayTeam']}", "game": game})
    return {"points": points, "margin": margins, "combined": combined}


def _winner_candidates(candidates: list[dict[str, Any]], *, maximize: bool) -> list[dict[str, Any]]:
    if not candidates:
        return []
    best = (max if maximize else min)(candidate["value"] for candidate in candidates)
    return [candidate for candidate in candidates if candidate["value"] == best]


def _record_row(
    *, key: str, title: str, candidates: list[dict[str, Any]], week_candidates: list[dict[str, Any]],
    previous_candidates: list[dict[str, Any]], sample_size: int, scope: str,
) -> dict[str, Any]:
    records = _winner_candidates(candidates, maximize=True)
    current_best = _winner_candidates(week_candidates, maximize=True)
    previous_best = _winner_candidates(previous_candidates, maximize=True)
    record_value = records[0]["value"] if records else None
    week_value = current_best[0]["value"] if current_best else None
    previous_value = previous_best[0]["value"] if previous_best else None
    if not records:
        summary = "Нет завершённых матчей в доступной выборке."
    else:
        holders = ", ".join(
            f"{item['team']} · сезон {int(item['game']['seasonIndex']) + 1}, неделя {int(item['game']['weekIndex']) + 1}"
            for item in records
        )
        if week_value is None:
            summary = f"Доступный рекорд — {record_value:g}; {holders}. На выбранной неделе нет завершённых матчей."
        elif previous_value is None:
            current_holders = ", ".join(f"{item['team']} ({item['value']:g})" for item in current_best)
            summary = f"{current_holders} — первый результат в доступной истории для этой метрики."
        elif week_value > previous_value:
            current_holders = ", ".join(f"{item['team']} ({item['value']:g})" for item in current_best)
            summary = f"{current_holders} установила новый рекорд недели: {week_value:g}. Предыдущий максимум — {previous_value:g}."
        elif week_value == previous_value:
            current_holders = ", ".join(f"{item['team']} ({item['value']:g})" for item in current_best)
            summary = f"{current_holders} повторила рекорд недели на {week_value:g}. Предыдущие держатели: {', '.join(item['team'] for item in previous_best)}."
        else:
            current_holders = ", ".join(f"{item['team']} ({item['value']:g})" for item in current_best)
            summary = f"Лучший результат недели — {current_holders}; предыдущий максимум — {previous_value:g} ({', '.join(item['team'] for item in previous_best)})."
    source_games = []
    for candidate in [*records, *previous_best, *current_best]:
        row = candidate["game"]
        if _game_id(row) not in {item["gameId"] for item in source_games}:
            source_games.append(_source_game(row))
    return {
        "id": f"record:{key}",
        "kind": "record",
        "title": title,
        "summary": summary,
        "values": {"recordValue": record_value, "previousValue": previous_value, "weekBest": week_value},
        "missingReason": "Нет завершённых матчей для расчёта." if not records else None,
        "nullReasons": {
            key: reason for key, reason in (
                ("recordValue", "Нет завершённых матчей в доступной истории."),
                ("previousValue", "Нет более раннего завершённого матча для сравнения."),
                ("weekBest", "В выбранной неделе нет завершённых матчей без Force Win."),
            ) if {"recordValue": record_value, "previousValue": previous_value, "weekBest": week_value}[key] is None
        },
        "sampleSize": sample_size,
        "scope": scope,
        "source": {"path": "MEGA_games.csv", "gameReferences": source_games},
    }


def _player_record_rows(
    *, player_rows: dict[str, dict[str, Any]], discarded: set[str], games_by_id: dict[str, dict[str, Any]],
    week_index: int, evidence_hashes: dict[str, str],
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    eligible: dict[str, list[dict[str, Any]]] = {field: [] for field, _, _ in PLAYER_METRICS}
    for row_id, player in player_rows.items():
        if row_id in discarded:
            continue
        game_id = str(player.get("game", ""))
        game = games_by_id.get(game_id)
        if game is None or is_force_win(game) or int(game["weekIndex"]) > week_index:
            continue
        for field, _, _ in PLAYER_METRICS:
            raw_value = player.get(field)
            if raw_value is None or raw_value == "":
                continue
            value = number(raw_value, field=f"{row_id}/{field}")
            if value > 0:
                eligible[field].append({"value": value, "player": player, "rowId": row_id, "game": game})

    for field, label, unit in PLAYER_METRICS:
        all_candidates = eligible[field]
        weekly = [candidate for candidate in all_candidates if int(candidate["game"]["weekIndex"]) == week_index]
        all_best = _winner_candidates(all_candidates, maximize=True)
        week_best = _winner_candidates(weekly, maximize=True)
        if week_best:
            best_value = week_best[0]["value"]
            holders = ", ".join(
                f"{candidate['player']['playerName']} ({candidate['player']['team']})"
                for candidate in week_best
            )
            count_unit = player_unit(field, best_value)
            if all_best and best_value >= all_best[0]["value"]:
                summary = f"{holders}: {display_number(best_value)} {count_unit}; лучший результат в сохранённых протоколах сезона."
            else:
                summary = f"{holders}: {display_number(best_value)} {count_unit}; сезонный максимум — {display_number(all_best[0]['value'])} {player_unit(field, all_best[0]['value'])}."
            missing_reason = None
        else:
            best_value = None
            summary = "Нет подтверждённого положительного результата в выбранной неделе."
            missing_reason = "В выбранной неделе нет завершённого не-Force-Win протокола с положительным значением этой метрики."
        if all_best:
            historic_value = all_best[0]["value"]
            history_holders = ", ".join(
                f"{candidate['player']['playerName']} ({candidate['player']['team']}), неделя {int(candidate['game']['weekIndex']) + 1}"
                for candidate in all_best
            )
            historic_unit = player_unit(field, historic_value)
            summary += f" Лидер доступных протоколов сезона: {history_holders} — {display_number(historic_value)} {historic_unit}."
        else:
            historic_value = None
            summary += " В сохранённых протоколах сезона нет наблюдений этой метрики."
        refs = []
        for candidate in [*week_best, *all_best]:
            game_id = _game_id(candidate["game"])
            if game_id not in {item["gameId"] for item in refs}:
                refs.append({
                    "gameId": game_id,
                    "statRowId": candidate["rowId"],
                    "evidenceSha256": evidence_hashes.get(f"games/{game_id}.json"),
                    "seasonIndex": int(candidate["game"]["seasonIndex"]),
                    "weekIndex": int(candidate["game"]["weekIndex"]),
                })
        rows.append({
            "id": f"player-record:{field}",
            "kind": "record",
            "title": f"Протоколы сезона · {label.lower()}",
            "summary": summary,
            "values": {"weekBest": best_value, "seasonBest": historic_value},
            "missingReason": missing_reason,
            "nullReasons": {key: missing_reason for key, value in (("weekBest", best_value), ("seasonBest", historic_value))
                            if value is None and missing_reason},
            "sampleSize": len(all_candidates),
            "scope": "snapshot-bound current-season game protocols",
            "source": {"path": "data/performance_evidence/manifest.json", "gameReferences": refs},
        })
    return rows


def _week_rows(
    *, week_games: list[dict[str, Any]], all_history: list[dict[str, Any]], next_games: list[dict[str, Any]],
    captures: dict[str, dict[str, Any]], player_rows: dict[str, dict[str, Any]], discarded: set[str],
    games_by_id: dict[str, dict[str, Any]], evidence_hashes: dict[str, str], season_index: int, week_index: int,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    completed = [game for game in week_games if _completed(game)]
    analytical = [game for game in completed if not is_force_win(game)]
    output: list[dict[str, Any]] = []

    for game in completed:
        home, away = _score(game, "homeScore"), _score(game, "awayScore")
        result = "ничья" if home == away else f"победа {game['homeTeam']}" if home > away else f"победа {game['awayTeam']}"
        fw = is_force_win(game)
        summary = f"{game['homeTeam']} {home} — {away} {game['awayTeam']}; {result}."
        if fw:
            summary += " Официальный результат с Force Win; игровой протокол исключён из аналитических фактов."
        output.append({
            "id": f"result:{_game_id(game)}", "kind": "result", "title": f"{game['homeTeam']} — {game['awayTeam']}",
            "summary": summary,
            "values": {"homeScore": home, "awayScore": away, "margin": abs(home - away), "totalPoints": home + away},
            "sampleSize": 1, "forceWin": fw, "source": _source_game(game),
        })

    weekly_candidates = _score_candidates(analytical)
    history_candidates = _score_candidates(all_history)
    previous_games = [game for game in all_history if int(game["seasonIndex"]) < season_index
                      or (int(game["seasonIndex"]) == season_index and int(game["weekIndex"]) < week_index)]
    previous_candidates = _score_candidates(previous_games)
    for key, title in (("points", "Командные очки за матч"), ("margin", "Разница в счёте"), ("combined", "Сумма очков матча")):
        output.append(_record_row(
            key=key, title=title, candidates=history_candidates[key], week_candidates=weekly_candidates[key],
            previous_candidates=previous_candidates[key],
            sample_size=len(history_candidates[key]), scope="completed non-Force-Win regular-season games in MEGA_games.csv",
        ))

    facts: list[tuple[str, str, list[dict[str, Any]]]] = [
        ("high-scoring", "Самый результативный матч недели", _winner_candidates(weekly_candidates["combined"], maximize=True)),
        ("largest-margin", "Крупнейшая победа недели", _winner_candidates(weekly_candidates["margin"], maximize=True)),
    ]
    closest = _winner_candidates(weekly_candidates["margin"], maximize=False)
    facts.append(("closest", "Самый плотный матч недели", closest))
    for key, title, candidates in facts:
        if candidates:
            for index, candidate in enumerate(candidates):
                game = candidate["game"]
                home, away = _score(game, "homeScore"), _score(game, "awayScore")
                winner, loser = (game["homeTeam"], game["awayTeam"]) if home > away else (game["awayTeam"], game["homeTeam"])
                gap = abs(home - away)
                score = f"{max(home, away)}:{min(home, away)}"
                values = {"homeScore": home, "awayScore": away}
                if key == "high-scoring":
                    total = home + away
                    detail = f"{game['homeTeam']} и {game['awayTeam']} набрали на двоих {total} {russian_count(total, 'очко', 'очка', 'очков')} ({home}:{away})."
                    values["combinedPoints"] = total
                else:
                    values["margin"] = gap
                    if not gap:
                        detail = f"{game['homeTeam']} и {game['awayTeam']} сыграли вничью {score}."
                    elif key == "largest-margin":
                        detail = f"{winner} обыграли {loser} {score} (+{gap})."
                    else:
                        detail = f"{winner} обыграли {loser} {score} с разницей в {gap} {russian_count(gap, 'очко', 'очка', 'очков')}."
                output.append({
                    "id": f"fact:{key}:{_game_id(game)}:{index}", "kind": "fact", "title": title,
                    "summary": detail, "values": values, "sampleSize": len(analytical), "source": _source_game(game),
                })
        else:
            output.append({
                "id": f"fact:{key}:none", "kind": "fact", "title": title,
                "summary": "Нет завершённых матчей без Force Win в выбранной неделе.", "values": {"value": None},
                "missingReason": "Нужен завершённый матч с игровым результатом.", "sampleSize": 0,
                "source": {"path": "MEGA_games.csv", "weekIndex": week_index},
            })

    team_performances: list[dict[str, Any]] = []
    for game in analytical:
        capture = captures.get(_game_id(game))
        if capture is None:
            continue
        for side in capture["sides"].values():
            stats = side["teamStats"]
            yards = stats.get("offTotalYds")
            if yards is not None:
                team_performances.append({"value": number(yards, field="offTotalYds"), "team": side["team"], "game": game})
    yard_leaders = _winner_candidates(team_performances, maximize=True)
    if yard_leaders:
        for index, leader in enumerate(yard_leaders):
            game = leader["game"]
            output.append({
                "id": f"fact:offense-yards:{_game_id(game)}:{leader['team']}:{index}", "kind": "fact",
                "title": "Лидер по ярдам в атаке", "summary": f"{leader['team']} набрали {display_number(leader['value'])} {russian_count(leader['value'], 'ярд', 'ярда', 'ярдов')} в атаке.",
                "values": {"offTotalYds": leader["value"]}, "sampleSize": len(team_performances),
                "source": {"path": "data/performance_evidence/manifest.json", "gameId": _game_id(game),
                           "evidenceSha256": evidence_hashes.get(f"games/{_game_id(game)}.json")},
            })

    hero_fields = (
        ("passYds", "Лучший пасующий", "ярдов передачи"),
        ("rushYds", "Лучший вынос", "ярдов на выносе"),
        ("recYds", "Лучший принимающий", "ярдов на приёме"),
        ("defSacks", "Лидер по sacks", "сэков"),
        ("defInts", "Лидер по перехватам", "перехватов"),
    )
    player_candidates: dict[str, list[dict[str, Any]]] = {field: [] for field, _, _ in hero_fields}
    for row_id, player in player_rows.items():
        if row_id in discarded:
            continue
        game_id = str(player.get("game", ""))
        game = games_by_id.get(game_id)
        if game is None or int(game["weekIndex"]) != week_index or game not in analytical:
            continue
        for field, _, _ in hero_fields:
            raw_value = player.get(field)
            if raw_value is not None and raw_value != "":
                value = number(raw_value, field=f"{row_id}/{field}")
                if value > 0:
                    player_candidates[field].append({"value": value, "player": player, "rowId": row_id, "game": game})
    for field, title, unit in hero_fields:
        best = _winner_candidates(player_candidates[field], maximize=True)
        if not best:
            output.append({
                "id": f"hero:{field}", "kind": "hero", "title": title,
                "summary": "Нет подтверждённого положительного результата в доступных протоколах недели.",
                "values": {field: None},
                "missingReason": "Нет завершённого не-Force-Win протокола с положительным значением этой метрики.",
                "sampleSize": 0, "source": {"path": "data/performance_evidence/manifest.json", "weekIndex": week_index},
            })
            continue
        names = ", ".join(f"{candidate['player']['playerName']} ({candidate['player']['team']})" for candidate in best)
        value = best[0]["value"]
        count_unit = player_unit(field, value)
        refs = [{"gameId": _game_id(candidate["game"]), "statRowId": candidate["rowId"],
                 "evidenceSha256": evidence_hashes.get(f"games/{_game_id(candidate['game'])}.json")} for candidate in best]
        output.append({
            "id": f"hero:{field}", "kind": "hero", "title": title,
            "summary": f"{names}: {display_number(value)} {count_unit}" + (" (разделили лидерство)." if len(best) > 1 else "."),
            "values": {field: value}, "sampleSize": len(player_candidates[field]),
            "source": {"path": "data/performance_evidence/manifest.json", "gameReferences": refs},
        })

    for game in next_games:
        output.append({
            "id": f"next:{_game_id(game)}", "kind": "next", "title": f"{game['homeTeam']} — {game['awayTeam']}",
            "summary": f"Следующий регулярный матч · неделя {int(game['weekIndex']) + 1}.",
            "values": {"homeScore": None, "awayScore": None}, "missingReason": "Матч ещё не сыгран.",
            "sampleSize": 0, "source": _source_game(game),
        })
    return output, completed


def _copy_text(*, season_number: int, week_index: int, complete: bool, rows: list[dict[str, Any]]) -> str:
    result_rows = [row for row in rows if row["kind"] == "result"]
    hero_rows = [row for row in rows if row["kind"] == "hero" and row.get("values", {}).get(next(iter(row.get("values", {})), "")) is not None]
    next_rows = [row for row in rows if row["kind"] == "next"]
    extra_rows = [row for row in rows if row["kind"] == "extra"]
    status = "итоги" if complete else "промежуточные итоги"
    lines = [f"MEGA · сезон {season_number}, неделя {week_index + 1} · {status}"]
    if result_rows:
        lines.extend(f"• {row['summary']}" for row in result_rows)
    else:
        lines.append("• Завершённых матчей пока нет.")
    if hero_rows:
        lines.extend(f"• {row['summary']}" for row in hero_rows[:3])
    if next_rows:
        lines.append("Следующие матчи: " + "; ".join(row["title"] for row in next_rows))
    if extra_rows:
        lines.extend(f"• {row['title']}: {row['summary']}" for row in extra_rows[:2])
    return "\n".join(lines)


def build_report(root: Path, *, week_index: int | None = None, additional_reports: list[Path] | None = None) -> dict[str, Any]:
    root = Path(root).resolve()
    metadata_path = root / "docs/data/import_metadata.json"
    cycle = CycleContext.from_file(metadata_path, root)
    selected_week = cycle.export_week_index if week_index is None else as_int(week_index, field="weekIndex")
    if not 0 <= selected_week < 18:
        raise ValueError("weekIndex must be a regular-season index from 0 to 17")

    source = evidence_source(root)
    evidence_manifest_path = source / "manifest.json"
    evidence_manifest = json.loads(evidence_manifest_path.read_text(encoding="utf-8"))
    if evidence_manifest.get("snapshotId") != cycle.snapshot_id:
        raise ValueError(
            f"Performance evidence snapshotId {evidence_manifest.get('snapshotId')!r} "
            f"does not match import snapshot {cycle.snapshot_id!r}"
        )
    season_index = cycle.csv_season_index
    manifest, evidence_games, _, captures, player_rows, _ = load_evidence(root, source, season_index)
    teams = load_csv(root / "MEGA_teams.csv")
    current_teams = {row["displayName"] for row in teams if int(row["seasonIndex"]) == season_index}
    raw_games = load_csv(root / "MEGA_games.csv")
    all_regular = [row for row in raw_games if is_regular_season_game(row)]
    active_all = [row for row in all_regular if not flag(row.get("is_superseded", "False"))]
    current_games = [row for row in active_all if int(row["seasonIndex"]) == season_index]
    if any(row["homeTeam"] not in current_teams or row["awayTeam"] not in current_teams for row in current_games):
        raise ValueError("An active-season game uses a team missing from MEGA_teams.csv")
    ids = [_game_id(row) for row in current_games]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate active-season game IDs after superseded rows were removed")
    games_by_id = {_game_id(row): row for row in current_games}
    if set(evidence_games) != set(games_by_id):
        raise ValueError("Completed-game evidence inventory does not match the active snapshot")
    discarded, _ = resolve_stat_identities(player_rows, source, {
        row["displayName"]: row for row in teams if int(row["seasonIndex"]) == season_index
    }, manifest)

    week_games = [row for row in current_games if int(row["weekIndex"]) == selected_week]
    completed_week = [row for row in week_games if _completed(row)]
    complete = bool(week_games) and len(completed_week) == len(week_games)
    scheduled_week = [row for row in week_games if not _completed(row) and str(row.get("status", "")) == "1"]
    upcoming_week_indexes = sorted({
        int(row["weekIndex"]) for row in current_games
        if int(row["weekIndex"]) > selected_week and not _completed(row) and str(row.get("status", "")) == "1"
    })
    next_index = upcoming_week_indexes[0] if upcoming_week_indexes else None
    next_games = [row for row in current_games if next_index is not None and int(row["weekIndex"]) == next_index
                  and not _completed(row) and str(row.get("status", "")) == "1"]
    all_history = [row for row in active_all if _completed(row) and not is_force_win(row)
                   and (int(row["seasonIndex"]) < season_index or int(row["weekIndex"]) <= selected_week)]
    rows, _ = _week_rows(
        week_games=week_games, all_history=all_history, next_games=next_games,
        captures=captures, player_rows=player_rows, discarded=discarded, games_by_id=games_by_id,
        evidence_hashes=manifest["evidenceHashes"], season_index=season_index, week_index=selected_week,
    )
    rows.extend(_player_record_rows(
        player_rows=player_rows, discarded=discarded, games_by_id=games_by_id, week_index=selected_week,
        evidence_hashes=manifest["evidenceHashes"],
    ))
    extra_rows, extra_sources = _extra_reports(additional_reports or [], cycle=cycle, week_index=selected_week)
    rows.extend(extra_rows)
    kind_order = {"result": 0, "fact": 1, "record": 2, "hero": 3, "next": 4, "extra": 5}
    rows.sort(key=lambda row: kind_order.get(row["kind"], 99))

    limitations = [
        "Неполная неделя показывает только завершённые матчи; выводы и текст для чата предварительные.",
        "Force Win остаётся в официальном счёте, но исключён из игровых фактов, героев и аналитических рекордов.",
        "Рекорды команд рассчитаны по доступным строкам MEGA_games.csv: регулярный сезон, завершённые матчи, без Force Win; архив не читается.",
        "Рекорды игроков сравниваются только с проверенными протоколами текущего сезона из performance evidence; протоколы прежних сезонов недоступны этому отчёту.",
        "Пропущенные, неподдерживаемые или нулевые значения не заменяются оценками.",
    ]
    if not additional_reports:
        limitations.append("Дополнительные рубрики не переданы: отчёт включает только результаты, факты, рекорды, героев и расписание.")
    if len(completed_week) < len(week_games):
        limitations.append(f"В выбранной неделе завершено {len(completed_week)} из {len(week_games)} матчей; данные могут измениться.")
    if not next_games:
        limitations.append("В доступном регулярном расписании не найден следующий запланированный матч.")

    sources = [
        {"path": "docs/data/import_metadata.json", "sha256": sha256(metadata_path), "role": "cycle and snapshot contract"},
        {"path": "MEGA_games.csv", "sha256": sha256(root / "MEGA_games.csv"), "role": "official results, schedule and team records"},
        {"path": "MEGA_teams.csv", "sha256": sha256(root / "MEGA_teams.csv"), "role": "active-season team identity"},
        {"path": "data/performance_evidence/manifest.json", "sha256": sha256(root / "data/performance_evidence/manifest.json"),
         "role": "verified game protocol inventory"},
    ]
    bundle_meta = evidence_manifest.get("storage", {})
    if bundle_meta.get("file"):
        sources.append({"path": f"data/performance_evidence/{bundle_meta['file']}", "sha256": bundle_meta.get("sha256"),
                        "role": "hash-checked protocol bundle"})
    sources.extend(extra_sources)

    period = {"stageIndex": 1, "weekNumber": selected_week + 1,
              "scheduledGames": len(week_games), "completedGames": len(completed_week),
              "remainingScheduledGames": len(scheduled_week), "complete": complete,
              "label": "итоговая" if complete else "предварительная"}
    report: dict[str, Any] = {
        "feature": "weekly", "schemaVersion": 1, "snapshotId": cycle.snapshot_id,
        "edition": cycle.edition, "seasonIndex": season_index, "seasonNumber": cycle.display_season,
        "calendarYear": cycle.calendar_year, "weekIndex": selected_week, "period": period,
        "sources": sources, "limitations": limitations, "rows": rows,
    }
    report["copyText"] = _copy_text(season_number=cycle.display_season, week_index=selected_week,
                                    complete=complete, rows=rows)
    return report


def render_html(report: dict[str, Any]) -> str:
    data = json.dumps(report, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    teams = json.loads((ASSET_DIR / "teams.json").read_text(encoding="utf-8"))
    team_logos: dict[str, str] = {}
    for team in teams:
        encoded = base64.b64encode((ASSET_DIR / "teams" / f"{team['code'].lower()}.png").read_bytes()).decode("ascii")
        for name in team["names"]:
            team_logos[name] = f"data:image/png;base64,{encoded}"
    logos = json.dumps(team_logos, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    title = f"MEGA Weekly · неделя {report['weekIndex'] + 1}"
    safe_title = html.escape(title)
    status_label = "Итоги недели" if report["period"]["complete"] else "Предварительные итоги"
    template = '''<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light">
  <link rel="icon" href="data:,">
  <title>__TITLE__</title>
  <style>
    :root{--paper:#faf6ec;--ink:#171610;--muted:#686257;--red:#c91b23;--blue:#b9dbe8;--rule:#a69f91;--thin:#d6d0c4}
    *{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0 auto;max-width:1600px;padding:0 3vw;background:var(--paper);color:var(--ink);font:16px/1.45 Arial,sans-serif}
    h1,h2,h3,p{margin-top:0}h1,h2,.big-number,.score,.mast strong,.table-score{font-family:"Arial Black",Arial,sans-serif;font-weight:900;letter-spacing:-.065em}
    .mast{display:flex;align-items:center;gap:4vw;padding:15px 0 13px;border-bottom:5px solid var(--red)}.mast strong{font-size:clamp(48px,6.1vw,92px);line-height:.9;letter-spacing:-.105em}.mast-nav{display:flex;align-items:center;gap:clamp(14px,2.4vw,36px);margin-right:auto;font-size:clamp(13px,1.3vw,20px);font-weight:bold}.mast-nav a{color:inherit;text-decoration:none}.mast-nav a:hover{text-decoration:underline;text-decoration-color:var(--red);text-decoration-thickness:3px;text-underline-offset:5px}.mast-tag{background:var(--red);color:white;padding:5px 9px;text-transform:uppercase;font-weight:bold;font-size:12px;letter-spacing:.08em}
    .edition{display:flex;justify-content:space-between;gap:12px;align-items:center;padding:11px 0;border-bottom:1px solid var(--ink);font-weight:bold}.edition-meta{display:flex;gap:10px;flex-wrap:wrap}.edition-dot{color:var(--red)}.edition button,.copy-button{border:0;border-bottom:2px solid var(--red);background:transparent;color:var(--ink);font:bold 14px Arial;padding:5px 0;cursor:pointer}.edition button:hover,.copy-button:hover{color:var(--red)}:focus-visible{outline:3px solid var(--red);outline-offset:3px}
    .front-page{display:grid;grid-template-columns:minmax(0,1.62fr) minmax(290px,.85fr);gap:clamp(24px,3vw,48px);padding:26px 0 28px;border-bottom:2px solid var(--ink)}.lead{min-width:0;padding-right:2vw}.kicker{display:inline-block;background:var(--red);color:white;padding:5px 10px;font:italic bold 16px Arial;letter-spacing:.015em}.lead h1{font-size:clamp(48px,6.15vw,96px);line-height:.93;letter-spacing:-.085em;margin:19px 0 12px;max-width:900px}.lead-deck{font-size:clamp(18px,1.55vw,24px);font-weight:bold;max-width:780px;margin-bottom:20px}.score-feature{display:flex;align-items:center;gap:clamp(10px,1.5vw,24px);width:max-content;max-width:100%;padding:12px 20px 5px 0;border-top:4px solid var(--red)}.team-side{display:flex;align-items:center;gap:9px;font-size:clamp(15px,1.5vw,22px);font-weight:bold}.team-mark{width:clamp(42px,4.7vw,72px);height:clamp(42px,4.7vw,72px);object-fit:contain;flex:0 0 auto}.score{font-size:clamp(52px,7vw,102px);line-height:.9;white-space:nowrap}.score-sep{font-size:24px;color:var(--red);font-weight:bold}.story-note{color:var(--muted);font-size:13px;font-weight:bold;margin:8px 0 0}
    .side-news{min-width:0;border-left:1px solid var(--rule);padding-left:clamp(20px,2.2vw,34px);display:flex;flex-direction:column;gap:25px}.section-title{font-size:clamp(24px,2.4vw,36px);line-height:1;margin:0 0 10px;padding-top:10px;border-top:4px solid var(--red)}.section-note{font-size:12px;color:var(--muted);margin:-3px 0 13px}.record-chart{display:grid;gap:13px}.record-item{position:relative;padding:0 0 11px;border-bottom:1px solid var(--thin)}.record-head{display:flex;justify-content:space-between;gap:10px;font-weight:bold;font-size:14px}.record-value{font:900 20px "Arial Black",Arial,sans-serif;white-space:nowrap}.record-status{display:flex;align-items:center;gap:6px;color:var(--muted);font-size:11px;margin:2px 0 7px}.status-square{width:10px;height:10px;display:inline-block;background:var(--red);flex:0 0 auto}.record-item[data-status="better"] .status-square{background:var(--blue)}.track{height:8px;background:#e6e1d7;position:relative;border-left:1px solid var(--rule)}.track-current{height:100%;background:var(--red);position:absolute;left:0;top:0}.record-item[data-status="better"] .track-current{background:var(--blue)}.track-marker{position:absolute;height:15px;width:2px;top:-3px;background:var(--ink);transform:translateX(-1px)}.track-label{display:flex;justify-content:space-between;color:var(--muted);font-size:10px;margin-top:3px}.legend{display:flex;gap:13px;flex-wrap:wrap;font-size:11px;color:var(--muted);margin-top:10px}.legend span{display:inline-flex;align-items:center;gap:5px}.legend i{display:inline-block;width:10px;height:10px;background:var(--blue)}.legend .negative{background:var(--red)}
    .section{padding:27px 0 29px;border-bottom:1px solid var(--ink)}.section-head{display:flex;justify-content:space-between;align-items:baseline;gap:16px;margin-bottom:12px}.section-head .section-title{flex:1;margin:0}.section-head p{margin:0;color:var(--muted);font-size:13px;font-weight:bold}.two-col{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:clamp(28px,4vw,64px)}.score-list,.hero-list,.fact-list,.next-list{list-style:none;padding:0;margin:0}.score-row{display:grid;grid-template-columns:minmax(0,1fr) 74px minmax(0,1fr);align-items:center;gap:10px;padding:8px 4px;border-bottom:1px solid var(--thin)}.score-team{display:flex;align-items:center;gap:9px;min-width:0;font-weight:bold}.score-team.away{justify-content:flex-end;text-align:right}.score-team img{width:30px;height:30px;object-fit:contain;flex:none}.score-team span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.table-score{text-align:center;font-size:21px;white-space:nowrap}.score-row.featured{border-top:3px solid var(--red);border-bottom:2px solid var(--red);margin-top:5px}.score-row.featured .table-score{font-size:25px}.hero-row{display:grid;grid-template-columns:62px minmax(0,1fr) auto;gap:10px;align-items:center;padding:9px 0;border-bottom:1px solid var(--thin)}.hero-row img{width:49px;height:49px;object-fit:contain}.hero-row h3{margin:0 0 3px;font-size:15px}.hero-row p{margin:0;color:var(--muted);font-size:12px}.hero-stat{font:900 23px "Arial Black",Arial,sans-serif;white-space:nowrap}.fact-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));border-top:1px solid var(--rule)}.fact{padding:14px 15px 12px 0;border-right:1px solid var(--thin);margin-right:15px}.fact:last-child{border-right:0;margin-right:0}.fact-label{font-size:11px;color:var(--red);font-weight:bold;text-transform:uppercase;letter-spacing:.05em}.fact p{font-size:14px;font-weight:bold;margin:5px 0 0}.next-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));column-gap:35px}.next-row{display:grid;grid-template-columns:minmax(0,1fr) 38px minmax(0,1fr);align-items:center;gap:7px;padding:7px 0;border-bottom:1px solid var(--thin);font-size:13px;font-weight:bold}.next-team{display:flex;align-items:center;gap:6px;min-width:0}.next-team:last-child{justify-content:flex-end;text-align:right}.next-team img{width:25px;height:25px;object-fit:contain;flex:none}.next-team span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.next-vs{text-align:center;color:var(--muted);font-size:10px;text-transform:uppercase}.archive{padding:25px 0 30px;border-bottom:1px solid var(--ink)}.filters{display:grid;grid-template-columns:minmax(0,1fr) 230px;gap:14px;margin:14px 0}.control label{display:block;color:var(--muted);font-size:11px;text-transform:uppercase;letter-spacing:.06em;font-weight:bold;margin-bottom:5px}.control input,.control select{width:100%;min-height:42px;border:1px solid var(--ink);border-radius:0;background:transparent;color:var(--ink);padding:8px 10px;font:16px Arial}.result-count{font-size:12px;color:var(--muted);margin:0 0 5px}.archive-row{display:grid;grid-template-columns:95px minmax(0,1fr) minmax(0,1.4fr) 155px;gap:12px;align-items:start;padding:11px 0;border-top:1px solid var(--thin)}.archive-kind{font-size:11px;text-transform:uppercase;font-weight:bold;color:var(--red);letter-spacing:.04em}.archive-row h3{font-size:15px;margin:0}.archive-row p{font-size:13px;margin:0}.archive-source{font-size:11px;color:var(--muted);overflow-wrap:anywhere}.empty{padding:18px 0;border-top:1px solid var(--thin);color:var(--muted)}.copy-area{display:flex;justify-content:space-between;align-items:center;gap:18px;padding:17px 0;border-bottom:1px solid var(--ink)}.copy-area h2{font-size:24px;margin:0}.copy-area textarea{position:absolute;width:1px;height:1px;opacity:0;pointer-events:none}.copy-state{font-size:12px;color:var(--muted);margin:0}details{padding:20px 0;border-bottom:1px solid var(--ink)}summary{cursor:pointer;font-weight:bold}pre{white-space:pre-wrap;overflow-wrap:anywhere;font:12px/1.45 Arial;color:#4e4a42;margin:12px 0 0}.limitations{padding-left:19px;color:#565147;font-size:13px}.limitations li{margin:7px 0}.footer{display:flex;justify-content:space-between;gap:12px;padding:12px 0 22px;font-size:11px;color:var(--muted);font-weight:bold}.foot-red{color:var(--red)}
    @media(max-width:850px){body{padding:0 4vw}.mast{flex-wrap:wrap;gap:12px}.mast strong{font-size:58px}.mast-nav{order:3;justify-content:space-between;width:100%;margin:2px 0 0;font-size:14px}.mast-tag{margin-left:auto}.front-page{grid-template-columns:minmax(0,1fr);gap:22px}.lead{padding:0}.side-news{border-left:0;border-top:1px solid var(--rule);padding:18px 0 0;display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:20px}.lead h1{font-size:clamp(43px,11vw,74px)}.team-mark{width:50px;height:50px}.score{font-size:clamp(57px,14vw,88px)}.fact-grid{grid-template-columns:repeat(2,minmax(0,1fr));row-gap:0}.fact{min-height:85px}.fact:nth-child(2){border-right:0;margin-right:0}.next-grid{column-gap:20px}.archive-row{grid-template-columns:80px minmax(0,1fr) minmax(0,1.2fr)}.archive-source{grid-column:2/-1}}
    @media(max-width:560px){body{padding:0 4vw}.mast{padding:12px 0 10px}.mast strong{font-size:53px}.mast-nav{font-size:12px;gap:8px}.mast-tag{font-size:10px}.edition{align-items:flex-start;font-size:12px}.edition button{font-size:12px;max-width:130px;text-align:right}.front-page{padding:20px 0 21px}.lead h1{font-size:clamp(38px,10.2vw,48px);line-height:.96;letter-spacing:-.095em;margin:15px 0 10px}.lead-deck{font-size:16px;margin-bottom:15px}.score-feature{gap:7px;padding-right:0}.team-side{display:grid;justify-items:center;gap:1px;font-size:12px}.team-side .team-mark{width:39px;height:39px}.score{font-size:clamp(52px,16vw,66px)}.score-sep{font-size:18px}.story-note{font-size:11px}.side-news{grid-template-columns:1fr;gap:21px}.section{padding:21px 0 23px}.section-head{align-items:flex-start;flex-direction:column;gap:4px}.section-title{font-size:28px}.two-col{grid-template-columns:1fr;gap:24px}.score-row{grid-template-columns:minmax(0,1fr) 60px minmax(0,1fr);gap:4px;padding:7px 0}.score-team{font-size:12px;gap:4px}.score-team img{width:25px;height:25px}.table-score{font-size:18px}.score-row.featured .table-score{font-size:21px}.hero-row{grid-template-columns:52px minmax(0,1fr) auto;gap:7px}.hero-row img{width:42px;height:42px}.hero-row h3{font-size:14px}.hero-stat{font-size:19px}.fact-grid{grid-template-columns:1fr 1fr}.fact{padding:11px 10px 11px 0;min-height:94px}.fact p{font-size:13px}.next-grid{grid-template-columns:1fr;column-gap:0}.next-row{font-size:13px}.filters{grid-template-columns:1fr;gap:8px}.archive-row{grid-template-columns:72px minmax(0,1fr);gap:5px 8px}.archive-row p{grid-column:2}.archive-source{grid-column:2}.copy-area{align-items:flex-start;flex-direction:column;gap:8px}.footer{flex-direction:column;gap:4px}}
    @media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
  </style>
</head>
<body>
<header class="mast"><strong>MEGA</strong><nav class="mast-nav" aria-label="Разделы выпуска"><a href="#results">СЧЁТ</a><a href="#heroes">ГЕРОИ</a><a href="#next">ДАЛЬШЕ</a><a href="#archive">ПОИСК</a></nav><span class="mast-tag">Еженедельник</span></header>
<div class="edition"><div class="edition-meta"><span>MADDEN 27</span><span class="edition-dot">/</span><span>СЕЗОН __SEASON__</span><span class="edition-dot">/</span><span>НЕДЕЛЯ __WEEK__</span><span class="edition-dot">/</span><span>__STATUS__ · __COMPLETED__ / __SCHEDULED__ МАТЧЕЙ</span></div><button id="copy-button" type="button">Копировать сводку ↓</button></div>
<main>
  <section class="front-page" aria-labelledby="lead-title"><article class="lead"><span class="kicker">Главная игра · неделя __WEEK__</span><h1 id="lead-title" data-bind="headline"></h1><p class="lead-deck" id="lead-deck"></p><div class="score-feature" id="feature-score"></div><p class="story-note" id="story-note"></p></article><aside class="side-news"><section><h2 class="section-title">Планка рекорда</h2><p class="section-note">Текущий максимум недели и прежний ориентир</p><div class="record-chart" id="record-chart"></div><div class="legend" aria-label="Цвета сравнения"><span><i></i>выше прежнего максимума</span><span><i class="negative"></i>ниже ориентира</span></div><p class="section-note">Положение на шкале показывает число. Цвет показывает результат сравнения.</p></section><section><h2 class="section-title">Три строки недели</h2><ul class="fact-list" id="quick-facts"></ul></section></aside></section>
  <section class="section two-col" id="results"><section><div class="section-head"><h2 class="section-title">Табло</h2><p>Завершено __COMPLETED__ из __SCHEDULED__ матчей</p></div><div id="scoreboard" class="score-list"></div></section><section id="heroes"><div class="section-head"><h2 class="section-title">Герои недели</h2><p>Проверенные игровые протоколы</p></div><div id="hero-list" class="hero-list"></div></section></section>
  <section class="section" aria-labelledby="facts-title"><div class="section-head"><h2 id="facts-title" class="section-title">Что случилось</h2><p>Факты по счёту и командной статистике</p></div><div class="fact-grid" id="fact-grid"></div></section>
  <section class="section" id="next"><div class="section-head"><h2 class="section-title">Следующая неделя</h2><p id="next-caption"></p></div><div class="next-grid" id="next-grid"></div></section>
  <section class="archive" id="archive" aria-labelledby="archive-title"><div class="section-head"><h2 id="archive-title" class="section-title">Все рубрики</h2><p>Фильтр по тексту и типу</p></div><div class="filters"><div class="control"><label for="search">Команда, игрок, матч</label><input id="search" type="search" placeholder="Например, Falcons или Carson Beck" autocomplete="off"></div><div class="control"><label for="kind">Раздел выпуска</label><select id="kind"><option value="all">Все разделы</option><option value="result">Результаты</option><option value="fact">Факты</option><option value="record">Рекорды</option><option value="hero">Герои</option><option value="next">Следующие матчи</option><option value="extra">Дополнительные рубрики</option></select></div></div><p class="result-count" id="count" aria-live="polite"></p><div id="cards"></div></section>
  <section class="copy-area" id="copy-area"><div><h2>Сводка для чата</h2><p id="copy-status" class="copy-state" aria-live="polite">Кнопка копирует текстовый итог текущего выпуска.</p></div><button class="copy-button" id="copy-button-bottom" type="button">Скопировать текст</button><textarea id="copy-text" readonly aria-label="Текст для копирования"></textarea></section>
  <section aria-labelledby="limits-title"><details><summary id="limits-title">Источники, методика и ограничения</summary><ul class="limitations" id="limitations"></ul><pre id="sources"></pre></details></section>
</main><footer class="footer"><span>MEGA WEEKLY · СЕЗОН __SEASON__ · НЕДЕЛЯ __WEEK__</span><span>SNAPSHOT <span class="foot-red">__SNAPSHOT__</span></span></footer>
<script>
const report = __REPORT__;
const teamLogos = __LOGOS__;
const labels = {result:"Результат",fact:"Факт",record:"Рекорд",hero:"Герой недели",next:"Следующий матч",extra:"Дополнительная рубрика"};
const cards = document.getElementById("cards"), search = document.getElementById("search"), kind = document.getElementById("kind");
document.getElementById("copy-text").value = report.copyText;
document.getElementById("limitations").replaceChildren(...report.limitations.map((text) => { const li=document.createElement("li"); li.textContent=text; return li; }));
document.getElementById("sources").textContent = JSON.stringify(report.sources, null, 2);
function safeTeam(name){return String(name||"").trim()}
function logoFor(name){const key=safeTeam(name);return teamLogos[key]||Object.entries(teamLogos).find(([team])=>team.toLocaleLowerCase("en")==key.toLocaleLowerCase("en"))?.[1]||""}
function teamImage(name, className="team-mark"){const src=logoFor(name);if(!src)return null;const image=document.createElement("img");image.className=className;image.src=src;image.alt="";image.setAttribute("aria-hidden","true");return image}
function teamIn(text){const names=Object.keys(teamLogos).sort((a,b)=>b.length-a.length);return names.find((name)=>String(text||"").includes(name))||""}
function splitTeams(title){const parts=String(title||"").split(" — ");return parts.length===2?parts:["",""]}
function metricValue(value){return Number.isInteger(value)?String(value):String(value).replace(".",",")}
function makeTag(tag,className,text){const node=document.createElement(tag);if(className)node.className=className;node.textContent=text;return node}
function buildFrontPage(){
 const facts=report.rows.filter((row)=>row.kind==="fact"), results=report.rows.filter((row)=>row.kind==="result"), records=report.rows.filter((row)=>row.id.startsWith("record:"));
 const high=facts.find((row)=>row.id.startsWith("fact:high-scoring")), gameId=high?.source?.gameId, featured=results.find((row)=>row.source?.gameId===gameId)||results.slice().sort((a,b)=>(b.values?.totalPoints||0)-(a.values?.totalPoints||0))[0];
 const title=document.getElementById("lead-title"), deck=document.getElementById("lead-deck"), score=document.getElementById("feature-score"), note=document.getElementById("story-note");
 if(featured){const [home,away]=splitTeams(featured.title), homeScore=featured.values.homeScore,awayScore=featured.values.awayScore, margin=featured.values.margin;title.textContent=high?"Самая результативная игра недели":"Главный счёт недели";deck.textContent=high?high.summary:`${featured.summary} Разница в счёте — ${metricValue(margin)}.`;const left=document.createElement("div"),right=document.createElement("div");left.className="team-side";right.className="team-side";const leftImage=teamImage(home),rightImage=teamImage(away);if(leftImage)left.append(leftImage);left.append(makeTag("span","",home));if(rightImage)right.append(rightImage);right.append(makeTag("span","",away));score.append(left,makeTag("strong","score",`${metricValue(homeScore)}–${metricValue(awayScore)}`),right);note.textContent=`${metricValue(featured.values.totalPoints)} очков вместе · разница ${metricValue(margin)} · источник: игра ${featured.source.gameId}.`}
 const labels={points:"Очки команды",margin:"Разница счёта",combined:"Очки матча"},chart=document.getElementById("record-chart");
 for(const row of records.filter((item)=>["record:points","record:margin","record:combined"].includes(item.id))){const value=row.values.weekBest,previous=row.values.previousValue,better=value>previous,scale=Math.max(value,previous,1)*1.12,item=document.createElement("div");item.className="record-item";item.dataset.status=better?"better":"below";const head=document.createElement("div");head.className="record-head";head.append(makeTag("span","",labels[row.id.slice(7)]),makeTag("span","record-value",metricValue(value)));const status=makeTag("div","record-status",`${better?"Новый максимум":"До прежнего максимума"} · было ${metricValue(previous)}`);const square=document.createElement("i");square.className="status-square";square.setAttribute("aria-hidden","true");status.prepend(square);const track=document.createElement("div");track.className="track";track.setAttribute("role","img");track.setAttribute("aria-label",`${labels[row.id.slice(7)]}: неделя ${metricValue(value)}, прежний максимум ${metricValue(previous)}`);const current=document.createElement("span");current.className="track-current";current.style.width=`${Math.max(3,Math.min(100,value/scale*100))}%`;const marker=document.createElement("span");marker.className="track-marker";marker.style.left=`${Math.min(100,previous/scale*100)}%`;track.append(current,marker);const axis=makeTag("div","track-label","");axis.append(makeTag("span","","0"),makeTag("span","",`черта: ${metricValue(previous)}`));item.append(head,status,track,axis);chart.append(item)}
 const quick=document.getElementById("quick-facts");facts.slice(0,3).forEach((row)=>{const li=document.createElement("li");li.className="hero-row";const team=teamIn(row.summary),image=teamImage(team,"team-mark");if(image){image.style.width="37px";image.style.height="37px";li.append(image)}else li.append(makeTag("span","","—"));const text=document.createElement("div");text.append(makeTag("h3","",row.title),makeTag("p","",row.summary));li.append(text);quick.append(li)});
 const scoreboard=document.getElementById("scoreboard");results.forEach((row)=>{const [home,away]=splitTeams(row.title),values=row.values,li=document.createElement("div");li.className="score-row";if(row.source?.gameId===gameId)li.classList.add("featured");const homeCell=document.createElement("div"),awayCell=document.createElement("div");homeCell.className="score-team";awayCell.className="score-team away";const homeImage=teamImage(home,"team-mark"),awayImage=teamImage(away,"team-mark");if(homeImage)homeCell.append(homeImage);homeCell.append(makeTag("span","",home));awayCell.append(makeTag("span","",away));if(awayImage)awayCell.append(awayImage);li.append(homeCell,makeTag("strong","table-score",`${metricValue(values.homeScore)}–${metricValue(values.awayScore)}`),awayCell);scoreboard.append(li)});
 const heroes=document.getElementById("hero-list");report.rows.filter((row)=>row.kind==="hero").forEach((row)=>{const team=teamIn(row.summary),image=teamImage(team);const li=document.createElement("div");li.className="hero-row";if(image)li.append(image);else li.append(makeTag("span","","—"));const text=document.createElement("div");text.append(makeTag("h3","",row.title),makeTag("p","",row.summary));const value=Object.values(row.values||{}).find((entry)=>typeof entry==="number");li.append(text,makeTag("strong","hero-stat",value===undefined?"—":metricValue(value)));heroes.append(li)});
 const factGrid=document.getElementById("fact-grid");facts.forEach((row)=>{const item=document.createElement("article");item.className="fact";item.append(makeTag("span","fact-label",row.title),makeTag("p","",row.summary));factGrid.append(item)});
 const next=report.rows.filter((row)=>row.kind==="next"),nextGrid=document.getElementById("next-grid");next.forEach((row)=>{const [home,away]=splitTeams(row.title),item=document.createElement("div");item.className="next-row";const a=document.createElement("div"),b=document.createElement("div");a.className="next-team";b.className="next-team";const ai=teamImage(home,"team-mark"),bi=teamImage(away,"team-mark");if(ai)a.append(ai);a.append(makeTag("span","",home));b.append(makeTag("span","",away));if(bi)b.append(bi);item.append(a,makeTag("span","next-vs","vs"),b);nextGrid.append(item)});document.getElementById("next-caption").textContent=next.length?`Неделя ${next[0].source.weekIndex+1} · ${next.length} матчей`:"Расписание недоступно";
}
buildFrontPage();
function render() {
  const query = search.value.trim().toLocaleLowerCase("ru");
  const shown = report.rows.filter((row) => (kind.value === "all" || row.kind === kind.value) &&
    (!query || `${row.title} ${row.summary}`.toLocaleLowerCase("ru").includes(query)));
  cards.replaceChildren();
  document.getElementById("count").textContent = `${shown.length} из ${report.rows.length} рубрик`;
  if (!shown.length) { const empty=document.createElement("p"); empty.className="empty"; empty.textContent="Ничего не найдено. Измените фильтр или запрос."; cards.append(empty); return; }
  for (const row of shown) {
    const item=document.createElement("article"),badge=makeTag("span","archive-kind",labels[row.kind]||row.kind),heading=makeTag("h3","",row.title),text=makeTag("p","",row.summary),source=makeTag("span","archive-source",`n=${row.sampleSize} · ${row.source?.path||"report.json"}`);item.className="archive-row";item.append(badge,heading,text,source);
    if(row.missingReason){const reason=makeTag("p","archive-source",`Нет значения: ${row.missingReason}`);item.append(reason)}
    if(row.kind==="extra"){const details=document.createElement("details"),label=makeTag("summary","","Исходная строка рубрики"),raw=makeTag("pre","",JSON.stringify(row.content,null,2));details.append(label,raw);item.append(details)}cards.append(item);
  }
}
search.addEventListener("input", render); kind.addEventListener("change", render); render();
async function copySummary(){
  const status=document.getElementById("copy-status");
  try { await navigator.clipboard.writeText(report.copyText); status.textContent="Текст скопирован."; }
  catch { const text=document.getElementById("copy-text"); text.focus(); text.select(); status.textContent="Текст выделен; скопируйте его сочетанием клавиш."; }
}
document.getElementById("copy-button").addEventListener("click",copySummary);document.getElementById("copy-button-bottom").addEventListener("click",copySummary);
</script>
</body>
</html>
'''
    replacements = {
        "__TITLE__": safe_title, "__SEASON__": str(report["seasonNumber"]), "__WEEK__": str(report["weekIndex"] + 1),
        "__STATUS__": status_label.upper(), "__COMPLETED__": str(report["period"]["completedGames"]),
        "__SCHEDULED__": str(report["period"]["scheduledGames"]), "__SNAPSHOT__": html.escape(report["snapshotId"]),
        "__REPORT__": data, "__LOGOS__": logos,
    }
    for placeholder, value in replacements.items():
        template = template.replace(placeholder, value)
    return template


def write_report(root: Path, out: Path, *, week_index: int | None = None, additional_reports: list[Path] | None = None) -> dict[str, Any]:
    report = build_report(root, week_index=week_index, additional_reports=additional_reports)
    out = Path(out)
    if not out.is_absolute():
        out = Path(root).resolve() / out
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    (out / "index.html").write_text(render_html(report), encoding="utf-8")
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build an autonomous MEGA Weekly report")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="repository worktree root")
    parser.add_argument("--out", type=Path, required=True, help="output directory for index.html and report.json")
    parser.add_argument("--week-index", type=int, help="zero-based regular-season week; defaults to the export week")
    parser.add_argument("--report", type=Path, action="append", default=[], dest="additional_reports",
                        help="snapshot- and period-matched report.json for an extra rubric (repeatable)")
    args = parser.parse_args(argv)
    try:
        report = write_report(args.root, args.out, week_index=args.week_index, additional_reports=args.additional_reports)
    except (OSError, ValueError, KeyError) as exc:
        parser.error(str(exc))
    print(f"MEGA Weekly ready: {report['period']['completedGames']}/{report['period']['scheduledGames']} games; "
          f"{len(report['rows'])} rows; snapshot {report['snapshotId']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

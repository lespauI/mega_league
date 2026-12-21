"""Build a snapshot-verified local report about team playing style."""

import argparse
import hashlib
import json
import math
from pathlib import Path

from mega.inputs.evidence_bundle import evidence_source
from mega.inputs.games import is_force_win
from mega.stats.performance import load_evidence, resolve_stat_identities


FEATURE = "dna"
NEIGHBOR_METRICS = (
    "passShare",
    "passYardsPerAttempt",
    "rushYardsPerAttempt",
    "receptionShareWR",
    "receptionShareTE",
    "receptionShareRBFB",
    "receptionHHI",
    "interceptionRate",
    "defensiveIntsPerGame",
    "sacksPerGame",
)
METRIC_LABELS = {
    "passShare": "Доля пасовых попыток",
    "passYardsPerAttempt": "Пасовые ярды на попытку",
    "rushYardsPerAttempt": "Ярды выноса на попытку",
    "receptionShareWR": "Приёмы WR",
    "receptionShareTE": "Приёмы TE",
    "receptionShareRBFB": "Приёмы HB/FB",
    "receptionHHI": "Концентрация приёмов (HHI)",
    "interceptionRate": "INT на пасовую попытку",
    "defensiveIntsPerGame": "Перехваты за игру",
    "sacksPerGame": "Sacks за игру",
}
POSITIONS = ("WR", "TE", "RB/FB", "Прочие")


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def number(value):
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return None
    return parsed if math.isfinite(parsed) else None


def _add(target, key, value, missing):
    parsed = number(value)
    if parsed is None:
        missing.add(key)
    else:
        target[key] = target.get(key, 0.0) + parsed


def _position_group(position):
    value = str(position or "").strip().upper()
    if value == "WR":
        return "WR"
    if value == "TE":
        return "TE"
    if value in {"HB", "FB"}:
        return "RB/FB"
    return "Прочие"


def _new_total():
    return {
        "passAttempts": 0.0,
        "passYards": 0.0,
        "passInts": 0.0,
        "rushAttempts": 0.0,
        "rushYards": 0.0,
        "defensiveInts": 0.0,
        "sacks": 0.0,
        "receptions": 0.0,
        "positionReceptions": {position: 0.0 for position in POSITIONS},
        "receiverReceptions": {},
        "missingFields": set(),
        "games": 0,
        "forceWinsExcluded": 0,
    }


def collect_totals(games, captures, player_rows, discarded, teams, week_index):
    """Aggregate eligible game protocols through the declared week."""
    totals = {name: _new_total() for name in teams}
    for game_id, game in games.items():
        if int(game["weekIndex"]) > week_index or game_id not in captures:
            continue
        if is_force_win(game):
            for name in (game["homeTeam"], game["awayTeam"]):
                if name in totals:
                    totals[name]["forceWinsExcluded"] += 1
            continue
        for side_name in ("home", "away"):
            name = game[side_name + "Team"]
            if name not in totals:
                raise ValueError(f"Матч {game_id}: команда отсутствует в снимке MEGA_teams.csv: {name}")
            total = totals[name]
            total["games"] += 1
            side = captures[game_id]["sides"][side_name]
            for row_id in side["categories"]["passing"]:
                if row_id in discarded:
                    continue
                row = player_rows[row_id]
                _add(total, "passAttempts", row.get("passAtt"), total["missingFields"])
                _add(total, "passYards", row.get("passYds"), total["missingFields"])
                _add(total, "passInts", row.get("passInts"), total["missingFields"])
            for row_id in side["categories"]["rushing"]:
                if row_id in discarded:
                    continue
                row = player_rows[row_id]
                _add(total, "rushAttempts", row.get("rushAtt"), total["missingFields"])
                _add(total, "rushYards", row.get("rushYds"), total["missingFields"])
            for row_id in side["categories"]["receiving"]:
                if row_id in discarded:
                    continue
                row = player_rows[row_id]
                catches = number(row.get("recCatches"))
                if catches is None:
                    total["missingFields"].add("recCatches")
                    continue
                total["receptions"] += catches
                total["positionReceptions"][_position_group(row.get("position"))] += catches
                player_id = str(row.get("playerId") or "")
                if not player_id:
                    total["missingFields"].add("playerId")
                else:
                    total["receiverReceptions"][player_id] = total["receiverReceptions"].get(player_id, 0.0) + catches
            for row_id in side["categories"]["defense"]:
                if row_id in discarded:
                    continue
                row = player_rows[row_id]
                _add(total, "defensiveInts", row.get("defInts"), total["missingFields"])
                _add(total, "sacks", row.get("defSacks"), total["missingFields"])
    return totals


def derive_values(total):
    """Return raw counts, style indicators and explicit undefined reasons."""
    missing = total["missingFields"]
    raw = {
        "games": total["games"],
        "forceWinsExcluded": total["forceWinsExcluded"],
        "passAttempts": None if "passAttempts" in missing else total["passAttempts"],
        "passYards": None if "passYards" in missing else total["passYards"],
        "passInts": None if "passInts" in missing else total["passInts"],
        "rushAttempts": None if "rushAttempts" in missing else total["rushAttempts"],
        "rushYards": None if "rushYards" in missing else total["rushYards"],
        "defensiveInts": None if "defensiveInts" in missing else total["defensiveInts"],
        "sacks": None if "sacks" in missing else total["sacks"],
        "receptions": None if "recCatches" in missing else total["receptions"],
        "positionReceptions": {
            position: None if "recCatches" in missing else total["positionReceptions"][position]
            for position in POSITIONS
        },
        "topReceiverReceptions": max(total["receiverReceptions"].values(), default=0.0),
    }
    values, reasons = {}, {}

    def set_value(key, result, why=None):
        values[key] = result
        if result is None:
            reasons[key] = why or "В исходных протоколах нет нужного значения."

    pass_attempts, rush_attempts = raw["passAttempts"], raw["rushAttempts"]
    if pass_attempts is None or rush_attempts is None:
        set_value("passShare", None, "Не хватает пасовых или выносных попыток.")
    elif pass_attempts + rush_attempts == 0:
        set_value("passShare", None, "Нет пасовых и выносных попыток.")
    else:
        set_value("passShare", pass_attempts / (pass_attempts + rush_attempts))
    if pass_attempts is None:
        set_value("passYardsPerAttempt", None)
        set_value("interceptionRate", None)
    elif pass_attempts == 0:
        set_value("passYardsPerAttempt", None, "Ноль пасовых попыток.")
        set_value("interceptionRate", None, "Ноль пасовых попыток.")
    else:
        set_value("passYardsPerAttempt", raw["passYards"] / pass_attempts if raw["passYards"] is not None else None)
        set_value("interceptionRate", raw["passInts"] / pass_attempts if raw["passInts"] is not None else None)
    if rush_attempts is None:
        set_value("rushYardsPerAttempt", None)
    elif rush_attempts == 0:
        set_value("rushYardsPerAttempt", None, "Ноль выносных попыток.")
    else:
        set_value("rushYardsPerAttempt", raw["rushYards"] / rush_attempts if raw["rushYards"] is not None else None)

    for position, field in (("WR", "receptionShareWR"), ("TE", "receptionShareTE"),
                            ("RB/FB", "receptionShareRBFB"), ("Прочие", "receptionShareOther")):
        if raw["receptions"] is None:
            set_value(field, None)
        elif raw["receptions"] == 0:
            set_value(field, None, "Нет приёмов за включённые игры.")
        else:
            set_value(field, raw["positionReceptions"][position] / raw["receptions"])
    if raw["receptions"] is None:
        set_value("receptionHHI", None)
        set_value("topReceiverShare", None)
    elif raw["receptions"] == 0:
        set_value("receptionHHI", None, "Нет приёмов за включённые игры.")
        set_value("topReceiverShare", None, "Нет приёмов за включённые игры.")
    else:
        shares = [catches / raw["receptions"] for catches in total["receiverReceptions"].values()]
        set_value("receptionHHI", sum(share * share for share in shares))
        set_value("topReceiverShare", raw["topReceiverReceptions"] / raw["receptions"])

    for key, raw_key in (("defensiveIntsPerGame", "defensiveInts"), ("sacksPerGame", "sacks")):
        if raw[raw_key] is None:
            set_value(key, None)
        elif total["games"] == 0:
            set_value(key, None, "Нет включённых матчей.")
        else:
            set_value(key, raw[raw_key] / total["games"])
    return raw, values, reasons


def _rank_rows(rows):
    for key in (*NEIGHBOR_METRICS, "receptionShareOther", "topReceiverShare"):
        unique = sorted({row["values"].get(key) for row in rows if row["values"].get(key) is not None}, reverse=True)
        for row in rows:
            value = row["values"].get(key)
            row.setdefault("ranks", {})[key] = unique.index(value) + 1 if value is not None and len(unique) > 1 else None


def _neighbors(rows):
    active, scales = [], {}
    for key in NEIGHBOR_METRICS:
        values = [row["values"].get(key) for row in rows if row["values"].get(key) is not None]
        if len(values) < 2:
            continue
        mean = sum(values) / len(values)
        sd = math.sqrt(sum((value - mean) ** 2 for value in values) / len(values))
        if sd > 1e-12:
            active.append(key)
            scales[key] = sd
    minimum = max(3, math.ceil(len(active) * 0.6))
    for row in rows:
        candidates = []
        for other in rows:
            if other["id"] == row["id"]:
                continue
            common = [key for key in active if row["values"].get(key) is not None and other["values"].get(key) is not None]
            if len(common) < minimum:
                continue
            squared = [((row["values"][key] - other["values"][key]) / scales[key]) ** 2 for key in common]
            candidates.append({
                "id": other["id"],
                "team": other["team"],
                "distance": math.sqrt(sum(squared) / len(squared)),
                "featuresUsed": len(common),
            })
        row["neighbors"] = sorted(candidates, key=lambda item: (item["distance"], item["team"].casefold()))[:3]
        row["neighborCoverage"] = {
            "availableFeatures": len(active),
            "minimumFeatures": minimum,
            "metricNames": [METRIC_LABELS[key] for key in active],
        }


def _quantile(values, q):
    ordered = sorted(values)
    if not ordered:
        return None
    position = (len(ordered) - 1) * q
    low, high = math.floor(position), math.ceil(position)
    return ordered[low] + (ordered[high] - ordered[low]) * (position - low)


def _archetypes(rows):
    distribution_metrics = (
        ("passYardsPerAttempt", 0.75, "Эффективный пас", "75-й перцентиль пасовых ярдов на попытку"),
        ("rushYardsPerAttempt", 0.75, "Эффективный вынос", "75-й перцентиль ярдов выноса на попытку"),
        ("receptionHHI", 0.75, "Концентрация приёмов", "верхний квартиль HHI приёмов"),
        ("receptionHHI", 0.25, "Распределённые приёмы", "нижний квартиль HHI приёмов"),
        ("interceptionRate", 0.75, "Высокая доля INT", "верхний квартиль INT на пасовую попытку"),
        ("defensiveIntsPerGame", 0.75, "Частые перехваты", "верхний квартиль перехватов за игру"),
        ("sacksPerGame", 0.75, "Активный pass rush по sacks", "верхний квартиль sacks за игру"),
    )
    pass_values = [row["values"]["passShare"] for row in rows if row["values"].get("passShare") is not None]
    median = _quantile(pass_values, 0.5)
    for row in rows:
        tags = []
        pass_share = row["values"].get("passShare")
        if median is not None and pass_share is not None:
            tags.append({
                "name": "Пасс-first относительно лиги" if pass_share > median else
                        "Вынос-first относительно лиги" if pass_share < median else "Баланс паса и выноса около медианы",
                "rule": f"Доля паса {pass_share:.1%}; медиана лиги {median:.1%}.",
            })
        for key, q, label, rule in distribution_metrics:
            values = [item["values"].get(key) for item in rows if item["values"].get(key) is not None]
            if len(values) < 4 or max(values) - min(values) <= 1e-12:
                continue
            threshold = _quantile(values, q)
            value = row["values"].get(key)
            if value is None:
                continue
            meets = value >= threshold if q == 0.75 else value <= threshold
            if meets:
                tags.append({"name": label, "rule": f"{rule}: порог {threshold:.3f}, значение {value:.3f}."})
        row["archetypes"] = tags or [{"name": "Недостаточно данных для яркого профиля", "rule": "Доступные показатели не пересекли пороги описательных архетипов."}]


def _validate_snapshot(root, metadata, manifest):
    if metadata.get("snapshotId") != manifest.get("snapshotId"):
        raise ValueError("snapshotId import_metadata.json и performance evidence не совпадает")
    season_index = int(metadata["seasonIndex"])
    if int(manifest.get("csvSeasonIndex", -1)) != season_index:
        raise ValueError("seasonIndex evidence не совпадает с текущим снимком")
    if int(metadata.get("exportStageIndex", -1)) != 1:
        raise ValueError("DNA-отчёт поддерживает только регулярный сезон (stageIndex=1)")
    week_index = int(metadata["exportWeekIndex"])
    if not 0 <= week_index <= 17:
        raise ValueError("weekIndex снимка вне диапазона регулярного сезона")
    imported = {item["path"]: item.get("workingSha256") or item.get("canonicalSha256") for item in metadata.get("inputs", [])}
    expected_hashes = manifest.get("inputHashes", {})
    for path, expected in expected_hashes.items():
        if path == "docs/data/import_metadata.json":
            if sha256(root / path) != expected:
                raise ValueError("Хеш import_metadata.json не совпадает с manifest evidence")
            continue
        if path not in imported or imported[path] != expected:
            raise ValueError(f"Хеш входа {path} не совпадает с import_metadata.json")
        if sha256(root / path) != expected:
            raise ValueError(f"Хеш входа {path} не совпадает с manifest evidence")
    for path in ("MEGA_games.csv", "MEGA_teams.csv"):
        if path not in expected_hashes:
            raise ValueError(f"Нет snapshot hash для используемого файла {path}")
    bundle_manifest = root / "data/performance_evidence/manifest.json"
    bundle = root / "data/performance_evidence/snapshot.tar.gz"
    sources = [
        {"path": "docs/data/import_metadata.json", "sha256": sha256(root / "docs/data/import_metadata.json"), "purpose": "Идентификатор, сезон и неделя активного снимка."},
        {"path": "MEGA_games.csv", "sha256": sha256(root / "MEGA_games.csv"), "purpose": "Фильтр сезона, стадии, недели, Force Win и заменённых игр."},
        {"path": "MEGA_teams.csv", "sha256": sha256(root / "MEGA_teams.csv"), "purpose": "Список команд и стабильные сокращения."},
        {"path": "data/performance_evidence/manifest.json", "sha256": sha256(bundle_manifest), "purpose": "Проверка состава, привязки и хешей протоколов."},
    ]
    if bundle.is_file():
        sources.append({"path": "data/performance_evidence/snapshot.tar.gz", "sha256": sha256(bundle), "purpose": "Проверенные протоколы игр и индивидуальные строки stats."})
    else:
        for path, expected in sorted(manifest.get("evidenceHashes", {}).items()):
            sources.append({"path": f"data/performance_evidence/{path}", "sha256": expected, "purpose": "Протокол, проверенный по evidenceHashes."})
    for path in sorted(expected_hashes):
        if path not in {"MEGA_games.csv", "MEGA_teams.csv", "docs/data/import_metadata.json"}:
            sources.append({"path": path, "sha256": expected_hashes[path], "purpose": "Проверен как вход активного снимка evidence; показатели считаются из протоколов игр."})
    return season_index, week_index, sources


def build_report(root, out):
    root, out = Path(root).resolve(), Path(out).resolve()
    metadata = json.loads((root / "docs/data/import_metadata.json").read_text(encoding="utf-8"))
    source = evidence_source(root)
    manifest, games, teams, captures, player_rows, _categories = load_evidence(root, source, int(metadata["seasonIndex"]))
    season_index, week_index, sources = _validate_snapshot(root, metadata, manifest)
    discarded, corrections = resolve_stat_identities(player_rows, source, teams, manifest)
    totals = collect_totals(games, captures, player_rows, discarded, teams, week_index)

    rows = []
    for team_name, team in teams.items():
        raw, values, reasons = derive_values(totals[team_name])
        raw_missing_reasons = {}
        raw_sources = {
            "passAttempts": "passAtt", "passYards": "passYds", "passInts": "passInts",
            "rushAttempts": "rushAtt", "rushYards": "rushYds", "defensiveInts": "defInts",
            "sacks": "defSacks", "receptions": "recCatches", "positionReceptions": "recCatches",
        }
        for field, source_field in raw_sources.items():
            if raw[field] is None:
                raw_missing_reasons[field] = f"Поле {source_field} отсутствует или некорректно в проверенных протоколах."
        team_id = str(team.get("abbrName") or team_name)
        rows.append({
            "id": team_id,
            "team": team_name,
            "conference": team.get("conferenceName"),
            "division": team.get("divisionName") or team.get("divName"),
            "sampleSize": raw["games"],
            "sampleCounts": {
                "teamGames": raw["games"],
                "passAttempts": raw["passAttempts"],
                "rushAttempts": raw["rushAttempts"],
                "receptions": raw["receptions"],
                "defenseGames": raw["games"],
            },
            "raw": raw,
            "rawMissingReasons": raw_missing_reasons,
            "values": values,
            "missingReasons": reasons,
        })
    ids = [row["id"] for row in rows]
    if len(set(ids)) != len(ids):
        raise ValueError("abbrName команд не уникальны; стабильные идентификаторы неоднозначны")
    _rank_rows(rows)
    _neighbors(rows)
    _archetypes(rows)

    schedule_week = [game for game in games.values() if int(game["weekIndex"]) == week_index]
    completed_week = [game for game in schedule_week if game["id"] in captures]
    partial = len(completed_week) < len(schedule_week)
    report = {
        "feature": FEATURE,
        "schemaVersion": 1,
        "snapshotId": metadata["snapshotId"],
        "seasonIndex": season_index,
        "weekIndex": week_index,
        "period": {
            "game": metadata.get("game"),
            "seasonNumber": metadata.get("seasonNumber"),
            "calendarYear": metadata.get("calendarYear"),
            "stageIndex": 1,
            "weekIndex": week_index,
            "weekLabel": week_index + 1,
            "completedCurrentWeekGames": len(completed_week),
            "scheduledCurrentWeekGames": len(schedule_week),
            "isPartialWeek": partial,
            "includedCompletedGames": sum(row["sampleSize"] for row in rows) // 2,
            "forceWinGamesExcluded": sum(row["raw"]["forceWinsExcluded"] for row in rows) // 2,
        },
        "sources": sources,
        "limitations": [
            "Стиль рассчитан по доступным завершённым матчам регулярного сезона до указанной недели; приёмка текущего незавершённого игрового дня предварительная.",
            "Матчи Force Win исключены из атакующих и защитных показателей обеих команд.",
            "Позиционное распределение использует долю приёмов, а концентрация — HHI долей приёмов игроков; targets в протоколах отсутствуют.",
            "Pass rush описан sacks за игру. Давление, blitz rate, глубина паса, маршруты и игровые схемы в этих агрегатах не измеряются.",
            "Сходство — экспериментальная евклидова дистанция по нормированным описательным показателям с одинаковым весом. Она не измеряет качество команды и не учитывает силу календаря.",
            "Малая выборка и частичная неделя могут заметно менять доли и эффективность; размер выборки показан для каждой команды.",
        ],
        "method": {
            "metrics": [{"key": key, "label": METRIC_LABELS[key]} for key in NEIGHBOR_METRICS],
            "positionGroups": list(POSITIONS),
            "positionShareOtherKey": "receptionShareOther",
            "rankMeaning": "Место по числовому значению внутри лиги; это описательное место, а не оценка качества.",
            "neighborNormalization": "Каждая непостоянная метрика приведена к z-score по командам с доступным значением; расстояние — корень среднего квадрата разниц.",
            "neighborWeights": {key: 1 for key in NEIGHBOR_METRICS},
            "neighborCoverageRule": "Минимум 3 общих непостоянных показателя и не менее 60% всех непостоянных показателей.",
            "neighborExcludedMetrics": {"receptionShareOther": "Доля прочих позиций показана отдельно, но не входит в расстояние: она является дополнением долей WR, TE и HB/FB до 100%."},
            "identityCorrections": len(corrections),
        },
        "rows": sorted(rows, key=lambda row: row["team"].casefold()),
    }
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    (out / "index.html").write_text(render_html(report), encoding="utf-8")
    return report


def render_html(report):
    from .web import render_html as render

    return render(report)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Build an autonomous team-style report from verified local game evidence.")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="Корень worktree с текущими входами")
    parser.add_argument("--out", type=Path, required=True, help="Каталог для index.html и report.json")
    args = parser.parse_args(argv)
    report = build_report(args.root, args.out)
    print(f"DNA report: {args.out / 'index.html'}")
    print(f"Snapshot: {report['snapshotId']} · сезон {report['period'].get('seasonNumber', report['seasonIndex'] + 1)} · weekIndex {report['weekIndex']}")
    print(f"Команд: {len(report['rows'])} · включено матчей: {report['period']['includedCompletedGames']}")


if __name__ == "__main__":
    main()

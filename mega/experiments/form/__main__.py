"""Build a snapshot-bound report of recent team form."""
import argparse
import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path
import re
import shutil

from mega.experiments import ASSET_DIR
from mega.inputs.evidence_bundle import evidence_source
from mega.inputs.games import flag, is_active_regular_season_game, is_force_win
from mega.inputs.csv import load_csv
from mega.stats.performance import load_evidence
from mega.experiments.form.template import HTML


METRICS = (
    ("pointsFor", "Очки атаки", 1, "pts"),
    ("yardsFor", "Ярды атаки", 1, "ярд"),
    ("pointsAgainst", "Очки защиты пропустила", -1, "pts"),
    ("yardsAgainst", "Ярды защиты пропустила", -1, "ярд"),
    ("turnoverDiff", "Баланс потерь", 1, "потери"),
    ("opponentWinPct", "Сложность календаря", 0, "%"),
)
COMPLETED_STATUSES = {"2", "3", "4"}
SOURCE_ROOT = Path(__file__).resolve().parents[3]
TEAM_BRANDS = json.loads((ASSET_DIR / "teams.json").read_text(encoding="utf-8"))


def number(value, field):
    try:
        result = float(value)
    except (TypeError, ValueError) as error:
        raise ValueError(f"Invalid numeric game statistic {field}: {value!r}") from error
    if not math.isfinite(result):
        raise ValueError(f"Non-finite game statistic {field}")
    return result


def slug(value):
    result = re.sub(r"[^a-z0-9]+", "-", str(value).strip().lower()).strip("-")
    return result or "team"


def side_game(game, capture, team, opponent, week):
    side = "home" if game["homeTeam"] == team else "away"
    other_side = "away" if side == "home" else "home"
    own = capture["sides"][side]
    other = capture["sides"][other_side]
    if own["team"] != team or other["team"] != opponent:
        raise ValueError(f"Captured sides differ for game {game['id']}")
    own_stats = own["teamStats"]
    other_stats = other["teamStats"]
    for stats in (own_stats, other_stats):
        if str(stats.get("game")) != game["id"] or int(stats.get("weekIndex", -1)) != week:
            raise ValueError(f"Team statistics belong to another game: {game['id']}")
    return {
        "id": str(game["id"]),
        "weekIndex": week,
        "opponent": opponent,
        "venue": "home" if side == "home" else "away",
        "pointsFor": int(game[side + "Score"]),
        "pointsAgainst": int(game[other_side + "Score"]),
        "yardsFor": number(own_stats["offTotalYds"], "offTotalYds"),
        "yardsAgainst": number(own_stats["defTotalYds"], "defTotalYds"),
        "turnoverDiff": number(own_stats["tODiff"], "tODiff"),
        "opponentWinPct": None,
        "opponentRecordBefore": None,
        "forceWin": is_force_win(game),
    }


def attach_opponent_records(game_rows):
    """Use each opponent's non-Force-Win record entering that week."""
    records = defaultdict(lambda: [0, 0, 0])
    by_week = defaultdict(list)
    for game in sorted(game_rows, key=lambda row: (row["weekIndex"], row["id"])):
        by_week[game["weekIndex"]].append(game)
    for week in sorted(by_week):
        for game in by_week[week]:
            opponent = game["opponent"]
            wins, losses, ties = records[opponent]
            games = wins + losses + ties
            game["opponentRecordBefore"] = {"wins": wins, "losses": losses, "ties": ties, "games": games}
            game["opponentWinPct"] = (wins + ties * 0.5) / games if games else None
        counted_ids = set()
        for game in by_week[week]:
            if game["forceWin"] or game["id"] in counted_ids:
                continue
            counted_ids.add(game["id"])
            own, opponent = game["team"], game["opponent"]
            if game["pointsFor"] > game["pointsAgainst"]:
                records[own][0] += 1
                records[opponent][1] += 1
            elif game["pointsFor"] < game["pointsAgainst"]:
                records[own][1] += 1
                records[opponent][0] += 1
            else:
                records[own][2] += 1
                records[opponent][2] += 1


def summarize(games):
    result = {"games": games, "sampleSize": len(games), "values": {}, "metricSamples": {}, "reasons": {}}
    for key, _, _, _ in METRICS:
        values = [g[key] for g in games if g[key] is not None]
        result["values"][key] = round(sum(values) / len(values), 3) if values else None
        result["metricSamples"][key] = len(values)
        result["reasons"][key] = None if values else (
            "У соперников не было сыгранных до матча игр." if key == "opponentWinPct"
            else "В выбранных играх нет числовых значений метрики."
        )
    return result


def team_brand(raw):
    code = str(raw.get("abbrName", "")).strip().upper()
    name = str(raw.get("displayName", "")).strip().casefold()
    for brand in TEAM_BRANDS:
        if code == brand["code"] or name in {value.casefold() for value in brand["names"]}:
            return {
                "code": brand["code"],
                "logo": f"assets/teams/{brand['code'].lower()}.png",
                "primaryColor": brand["primary"],
                "secondaryColor": brand["secondary"],
            }
    return {"code": raw.get("abbrName") or raw["displayName"], "logo": None,
            "primaryColor": "#171610", "secondaryColor": "#c91b23"}


def build_rows(teams, completed_games, captures):
    game_rows = []
    for game in completed_games:
        if game["status"] not in COMPLETED_STATUSES:
            continue
        if game["id"] not in captures:
            raise ValueError(f"Missing verified game evidence: {game['id']}")
        for team, opponent in ((game["homeTeam"], game["awayTeam"]), (game["awayTeam"], game["homeTeam"])):
            item = side_game(game, captures[game["id"]], team, opponent, int(game["weekIndex"]))
            item["team"] = team
            game_rows.append(item)
    attach_opponent_records(game_rows)

    grouped = defaultdict(list)
    for game in game_rows:
        if not game["forceWin"]:
            grouped[game["team"]].append(game)
    rows = []
    names = set()
    for raw in sorted(teams, key=lambda item: (item.get("abbrName", ""), item["displayName"])):
        name = raw["displayName"]
        abbr = raw.get("abbrName") or name
        if name in names:
            raise ValueError(f"Duplicate team in active snapshot: {name}")
        names.add(name)
        games = sorted(grouped[name], key=lambda item: (item["weekIndex"], item["id"]))
        current_games = games[-3:]
        full_comparison = len(games) >= 6
        previous_games = games[-6:-3] if full_comparison else []
        current = summarize(current_games)
        previous = summarize(previous_games) if full_comparison else None
        changes = {}
        for key, _, _, _ in METRICS:
            if not full_comparison:
                changes[key] = {"value": None, "reason": "Нужно шесть учтённых игр для сравнения двух полных отрезков."}
            elif current["values"][key] is None or previous["values"][key] is None:
                changes[key] = {"value": None, "reason": "Для одного из отрезков нет значения метрики."}
            else:
                changes[key] = {"value": round(current["values"][key] - previous["values"][key], 3), "reason": None}
        team_id = slug(abbr)
        if any(row["id"] == team_id for row in rows):
            team_id = slug(name)
        brand = team_brand(raw)
        rows.append({
            "id": team_id,
            "team": name,
            "abbreviation": abbr,
            **brand,
            "gamesCount": len(games),
            "fullComparisonAvailable": full_comparison,
            "gamesUntilComparison": max(0, 6 - len(games)),
            "current": current,
            "previous": previous,
            "changes": changes,
        })
    return rows


def build_report(root):
    root = Path(root).resolve()
    metadata_path = root / "docs/data/import_metadata.json"
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    season_index = int(metadata["seasonIndex"])
    snapshot_id = metadata["snapshotId"]
    source = evidence_source(root)
    manifest, games, teams, captures, _player_rows, _categories = load_evidence(root, source, season_index)
    if manifest.get("snapshotId") != snapshot_id:
        raise ValueError("Import metadata and game evidence refer to different snapshots")
    week_index = int(metadata["exportWeekIndex"])
    week_games = [g for g in games.values() if is_active_regular_season_game(g, season_index)
                  and int(g["weekIndex"]) == week_index]
    active_games = [g for g in games.values() if is_active_regular_season_game(g, season_index)
                    and g["status"] in COMPLETED_STATUSES]
    active_teams = [t for t in teams.values() if int(t["seasonIndex"]) == season_index]
    if not active_teams:
        raise ValueError("No teams in the active season snapshot")
    rows = build_rows(active_teams, active_games, captures)
    bundle = json.loads((root / "data/performance_evidence/manifest.json").read_text(encoding="utf-8"))
    input_sources = [{"path": name, "sha256": expected} for name, expected in sorted(manifest["inputHashes"].items())]
    input_sources.extend([
        {"path": "data/performance_evidence/manifest.json", "sha256": hashlib.sha256((root / "data/performance_evidence/manifest.json").read_bytes()).hexdigest()},
    ])
    if bundle.get("storage"):
        input_sources.append({"path": "data/performance_evidence/snapshot.tar.gz", "sha256": bundle["storage"]["sha256"]})
    brand_assets = []
    for path in [ASSET_DIR / "teams.json", ASSET_DIR / "ASSET_SOURCES.txt", *sorted((ASSET_DIR / "teams").glob("*.png"))]:
        brand_assets.append({"path": str(path.relative_to(SOURCE_ROOT)), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
    return {
        "feature": "form",
        "schemaVersion": 1,
        "snapshotId": snapshot_id,
        "seasonIndex": season_index,
        "weekIndex": week_index,
        "weekSummary": {
            "scheduledGames": len(week_games),
            "completedGames": sum(g["status"] in COMPLETED_STATUSES for g in week_games),
        },
        "sources": {
            "files": input_sources,
            "brandAssets": brand_assets,
            "evidenceGameCount": len(captures),
            "evidenceGamesSha256": bundle["evidenceHashes"],
            "calculation": "Последние три учтённые игры сравниваются с предыдущими тремя. Атака и защита — средние очки/ярды за игру; потери — средний tODiff; сложность — средний предматчевый процент побед соперника без Force Win.",
        },
        "limitations": [
            "Force Win исключён из формы и предматчевых записей соперников для обеих команд.",
            "Стадия фильтруется по регулярному сезону; superseded записи отбрасываются по контракту импорта.",
            "Процент соперника рассчитан только по сыгранным к началу недели играм без Force Win. В первом матче соперника выборки нет.",
            "До шести учтённых игр показывается текущий отрезок до трёх игр без сравнения с предыдущим отрезком.",
            "Изменения силы состава и прогнозов не рассчитываются: для них нужны два датированных снимка.",
        ],
        "rows": rows,
    }



def write_report(report, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    asset_out = out / "assets"
    asset_out.mkdir(exist_ok=True)
    shutil.copy2(ASSET_DIR / "teams.json", asset_out / "teams.json")
    shutil.copy2(ASSET_DIR / "ASSET_SOURCES.txt", asset_out / "ASSET_SOURCES.txt")
    shutil.copytree(ASSET_DIR / "teams", asset_out / "teams", dirs_exist_ok=True)
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    payload = json.dumps(report, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    (out / "index.html").write_text(HTML.replace("__REPORT__", payload), encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True, help="Корень worktree с текущим снимком")
    parser.add_argument("--out", type=Path, required=True, help="Каталог автономного отчёта")
    args = parser.parse_args(argv)
    report = build_report(args.root)
    write_report(report, args.out)
    print(f"Сформировано: {args.out / 'index.html'} и {args.out / 'report.json'}")
    print(f"Снимок {report['snapshotId']}; команд {len(report['rows'])}; сыгранных матчей в протоколах {report['sources']['evidenceGameCount']}")


if __name__ == "__main__":
    main()

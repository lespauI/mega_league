"""Build a snapshot-bound rooting report from the current playoff model."""

from __future__ import annotations

import argparse
import csv
import hashlib
import html
import json
import math
import random
import shutil
from pathlib import Path
from typing import Any

from mega.experiments import ASSET_DIR, forecast_week
from mega.inputs.cycle import CycleContext
from mega.inputs.games import is_active_regular_season_game
from mega.inputs.performance import excluded_game
from mega.inputs.evidence_bundle import verify_bundle
from scripts import calc_playoff_probabilities as playoff
from .view import render_html


OUTCOMES = ("H", "A", "T")
OUTCOME_NAMES = {"H": "Победа хозяев", "A": "Победа гостей", "T": "Ничья"}
OUTCOME_SHORT = {"H": "Победа хозяев", "A": "Победа гостей", "T": "Ничья"}
DEFAULT_SIMULATIONS = 10_000
MODEL_FILES = (
    "scripts/calc_playoff_probabilities.py",
    "mega/standings/match_probability.py",
    "mega/standings/records.py",
)


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_snapshot(root: Path, cycle: CycleContext) -> dict[str, Any]:
    """Check the active build and performance inputs without regenerating them."""
    build_path = root / "output/build_manifest.json"
    if not build_path.is_file():
        raise ValueError("Missing output/build_manifest.json for the active snapshot")
    build = json.loads(build_path.read_text(encoding="utf-8"))
    for key, expected in (
        ("complete", True),
        ("snapshotId", cycle.snapshot_id),
        ("csvSeasonIndex", cycle.csv_season_index),
        ("exportWeekIndex", cycle.export_week_index),
        ("eloSourceWeek", cycle.elo_source_week),
    ):
        if build.get(key) != expected:
            raise ValueError(f"Build manifest {key} does not match import metadata")

    artifacts = build.get("artifacts", {})
    relevant = ("output/ranked_sos_by_conference.csv",)
    for relative in relevant:
        expected = artifacts.get(relative)
        path = root / relative
        if not expected or not path.is_file() or sha256_file(path) != expected:
            raise ValueError(f"Active build artifact is missing or stale: {relative}")

    performance_path = root / "output/performance/manifest.json"
    if not performance_path.is_file():
        raise ValueError("Missing validated performance manifest")
    performance = json.loads(performance_path.read_text(encoding="utf-8"))
    if performance.get("complete") is not True or int(performance.get("csvSeasonIndex", -1)) != cycle.csv_season_index:
        raise ValueError("Performance manifest is incomplete or belongs to another season")
    if sha256_file(root / "spec/performance_policy.json") != performance.get("policyHash"):
        raise ValueError("Performance policy changed after its validated build")
    evidence_path = root / "data/performance_evidence/manifest.json"
    if sha256_file(evidence_path) != performance.get("evidenceManifestHash"):
        raise ValueError("Performance evidence manifest changed after its validated build")
    verify_bundle(root)
    for relative, expected in performance.get("inputHashes", {}).items():
        path = root / relative
        if not path.is_file() or sha256_file(path) != expected:
            raise ValueError(f"Performance input is missing or stale: {relative}")
    team_path = root / "output/performance/teams.csv"
    team_hash = performance.get("outputHashes", {}).get("output/performance/teams.csv")
    cached_team_hash = performance.get("outputHashes", {}).get(".cache/performance/inputs/MEGA_teams.csv")
    if not team_hash or team_hash != cached_team_hash or not team_path.is_file() or sha256_file(team_path) != team_hash:
        raise ValueError("Verified adjusted team ratings are missing or stale")
    for key in ("snapshotId", "csvSeasonIndex", "completedThroughWeek", "exportWeekIndex", "eloSourceWeek"):
        if key in performance and performance[key] != build.get(key):
            raise ValueError(f"Performance and build manifests disagree on {key}")
    return {"build": build, "performance": performance}


def load_model_inputs(root: Path, cycle: CycleContext) -> tuple[dict, list, dict, dict, dict]:
    """Load standings inputs while keeping the existing playoff rules intact."""
    team_path = root / "output/performance/teams.csv"
    teams_info: dict[str, dict[str, Any]] = {}
    with team_path.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            name = row.get("displayName", "").strip()
            if not name:
                continue
            streak_text = row.get("winLossStreak", "0")
            try:
                streak = int(streak_text)
                if streak > 127:
                    streak -= 256
            except (TypeError, ValueError):
                streak = 0
            teams_info[name] = {
                "division": row.get("divisionName", "").strip(),
                "conference": row.get("conferenceName", "").strip(),
                "win_streak": streak,
                "past_sos": 0.5,
            }
    if not teams_info:
        raise ValueError("Validated performance team file contains no teams")

    games: list[dict[str, Any]] = []
    with (root / "MEGA_games.csv").open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            if not is_active_regular_season_game(row, cycle.csv_season_index):
                continue
            status = int(row["status"]) if row.get("status") else 1
            games.append({
                "id": str(row.get("id", "")).strip(),
                "home": row["homeTeam"].strip(),
                "away": row["awayTeam"].strip(),
                "home_score": int(row["homeScore"]) if row.get("homeScore") else 0,
                "away_score": int(row["awayScore"]) if row.get("awayScore") else 0,
                "week": int(row["weekIndex"]) if row.get("weekIndex") else 0,
                "status": status,
                "performance_excluded": excluded_game(row),
                "completed": status in (2, 3, 4),
            })

    sos: dict[str, dict[str, str]] = {}
    with (root / "output/ranked_sos_by_conference.csv").open(encoding="utf-8", newline="") as stream:
        sos = {row["team"]: row for row in csv.DictReader(stream)}
    for name in teams_info:
        if name in sos:
            teams_info[name]["past_sos"] = float(sos[name]["past_ranked_sos_avg"])

    elo = playoff.load_elo_data(
        source_week=cycle.elo_source_week,
        root=root,
        season_index=cycle.csv_season_index,
    )
    from scripts.common import normalize_team_name
    for name in teams_info:
        teams_info[name]["elo"] = elo.get(normalize_team_name(name), playoff.DEFAULT_ELO)

    # This file is hash-identical to the adjusted MEGA_teams.csv cache artifact.
    # Its rank column is the latest validated Force-Win-free team rank consumed
    # by the existing simulator's strength-of-victory tiebreaker.
    rankings: dict[str, int] = {}
    for name, row in _read_csv(team_path):
        try:
            rankings[name] = int(row["rank"])
        except (KeyError, TypeError, ValueError):
            continue

    stats = playoff.calculate_team_stats(teams_info, games)
    performance_stats = playoff.calculate_team_stats(
        teams_info, [game for game in games if not game["performance_excluded"]]
    )
    for name in teams_info:
        teams_info[name]["performance_stats"] = performance_stats[name]
    return teams_info, games, sos, stats, rankings


def _read_csv(path: Path):
    with path.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    return [(row.get("displayName", "").strip(), row) for row in rows]


def _simulated_game_by_id(games: list[dict], simulated: list[dict], stats: dict) -> dict[str, dict]:
    pending = [game for game in games if not game["completed"] and not game["performance_excluded"]
               and game["home"] in stats and game["away"] in stats]
    if len(pending) != len(simulated):
        raise ValueError("Playoff model returned an unexpected number of future games")
    return {source["id"]: result for source, result in zip(pending, simulated)}


def run_shared_simulations(
    teams_info: dict,
    games: list[dict],
    stats: dict,
    sos: dict,
    rankings: dict,
    target_week: int,
    count: int,
    seed: int = 0,
) -> list[dict]:
    if count < 1:
        raise ValueError("Simulation count must be at least one")
    eligible_games = [game for game in games if game["completed"] or not game["performance_excluded"]]
    week_games = [game for game in eligible_games if not game["completed"] and game["week"] == target_week
                  and game["home"] in stats and game["away"] in stats]
    random_state = random.getstate()
    samples = []
    try:
        random.seed(seed)
        for _ in range(count):
            simulated = playoff.simulate_remaining_games(teams_info, stats, sos, eligible_games, rankings)
            postseason, _, _ = playoff.determine_playoff_teams(teams_info, stats, simulated)
            by_id = _simulated_game_by_id(eligible_games, simulated, stats)
            outcomes = []
            for game in week_games:
                result = by_id.get(game["id"])
                if result is None:
                    raise ValueError(f"Upcoming game {game['id']} was absent from the model sample")
                if result.get("is_tie"):
                    outcomes.append("T")
                elif result.get("winner") == game["home"]:
                    outcomes.append("H")
                else:
                    outcomes.append("A")

            playoff_teams = set(postseason["AFC"] + postseason["NFC"])
            records = {team: [stats[team]["W"], stats[team]["L"], stats[team]["T"]] for team in teams_info}
            for result in simulated:
                home, away = result["home"], result["away"]
                if result.get("is_tie"):
                    records[home][2] += 1
                    records[away][2] += 1
                else:
                    winner, loser = result["winner"], result["loser"]
                    records[winner][0] += 1
                    records[loser][1] += 1
            seeds = {}
            for conference in ("AFC", "NFC"):
                seeds.update({team: index for index, team in enumerate(postseason[conference], start=1)})
            samples.append({
                "outcomes": "".join(outcomes),
                "playoff_teams": playoff_teams,
                "seeds": seeds,
                "records": {team: f"{wins}-{losses}-{ties}" for team, (wins, losses, ties) in records.items()},
            })
    finally:
        random.setstate(random_state)
    return samples


def _wilson_margin(probability: float, count: int) -> float | None:
    if count <= 0:
        return None
    z = 1.96
    denominator = 1 + z * z / count
    half = z * math.sqrt(probability * (1 - probability) / count + z * z / (4 * count * count)) / denominator
    return half * 100


def build_report_data(
    *,
    cycle: dict,
    team_info: dict[str, dict],
    games: list[dict],
    samples: list[dict],
    seed: int = 0,
    sources: list[dict] | None = None,
    min_reliable_samples: int | None = None,
) -> dict:
    """Aggregate a shared ensemble into auditable conditional estimates."""
    if not samples:
        raise ValueError("At least one simulation sample is required")
    teams = sorted(team_info)
    count = len(samples)
    minimum = min_reliable_samples if min_reliable_samples is not None else max(100, math.ceil(count * 0.01))
    records: dict[str, dict[str, dict[str, int]]] = {team: {} for team in teams}
    seed_counts = {team: [0] * 7 for team in teams}
    playoff_counts = {team: 0 for team in teams}
    for sample in samples:
        for team in teams:
            if team in sample["playoff_teams"]:
                playoff_counts[team] += 1
            seed_position = sample.get("seeds", {}).get(team)
            if seed_position is not None and 1 <= int(seed_position) <= 7:
                seed_counts[team][int(seed_position) - 1] += 1
            record = sample.get("records", {}).get(team)
            if record:
                bucket = records[team].setdefault(record, {"sampleSize": 0, "playoffCount": 0})
                bucket["sampleSize"] += 1
                bucket["playoffCount"] += int(team in sample["playoff_teams"])

    team_rows = []
    for team in teams:
        probability = playoff_counts[team] / count
        scenarios = []
        for record, summary in sorted(records[team].items(), key=lambda item: (-item[1]["sampleSize"], item[0])):
            scenario_probability = summary["playoffCount"] / summary["sampleSize"]
            scenarios.append({
                "record": record,
                **summary,
                "playoffProbability": scenario_probability,
                "margin95": _wilson_margin(scenario_probability, summary["sampleSize"]),
                "reliable": summary["sampleSize"] >= minimum,
            })
        team_rows.append({
            "id": f"team:{team}",
            "team": team,
            "conference": team_info[team].get("conference", ""),
            "division": team_info[team].get("division", ""),
            "currentRecord": team_info[team].get("currentRecord", ""),
            "sampleSize": count,
            "playoffCount": playoff_counts[team],
            "playoffProbability": probability,
            "missProbability": 1 - probability,
            "margin95": _wilson_margin(probability, count),
            "seedCounts": seed_counts[team],
            "recordScenarios": scenarios,
        })

    conditional_rows = []
    game_rows = []
    validations = []
    observations = []
    for sample in samples:
        observations.append({
            "o": str(sample.get("outcomes", "")),
            "p": "".join("1" if team in sample["playoff_teams"] else "0" for team in teams),
        })

    for game_index, game in enumerate(games):
        outcome_summaries = {}
        for outcome in OUTCOMES:
            selected = [sample for sample in samples if sample.get("outcomes", "")[game_index:game_index + 1] == outcome]
            n = len(selected)
            team_values = {}
            for team in teams:
                made = sum(team in sample["playoff_teams"] for sample in selected)
                probability = made / n if n else None
                baseline = playoff_counts[team] / count
                margin = _wilson_margin(probability, n) if probability is not None else None
                row = {
                    "id": f"team:{team}:game:{game['id']}:{outcome}",
                    "team": team,
                    "gameId": str(game["id"]),
                    "outcome": outcome,
                    "sampleSize": n,
                    "playoffCount": made,
                    "playoffProbability": probability,
                    "deltaVsBaseline": probability - baseline if probability is not None else None,
                    "standardError": (math.sqrt(probability * (1 - probability) / n) if n else None),
                    "margin95": margin,
                    "reliable": n >= minimum,
                    "nullReason": "No simulations had this result" if not n else None,
                }
                conditional_rows.append(row)
                team_values[team] = {"probability": probability, "count": n}
            outcome_summaries[outcome] = {"sampleSize": n, "teams": team_values}

        valid_probabilities = [
            summary["sampleSize"] / count * summary["teams"][team]["probability"]
            for summary in outcome_summaries.values()
            for team in teams
            if summary["sampleSize"] and summary["teams"][team]["probability"] is not None
        ]
        reconstructed = {}
        for team in teams:
            reconstructed[team] = sum(
                summary["sampleSize"] / count * summary["teams"][team]["probability"]
                for summary in outcome_summaries.values()
                if summary["sampleSize"] and summary["teams"][team]["probability"] is not None
            )
        max_error = max((abs(reconstructed[team] - playoff_counts[team] / count) for team in teams), default=0.0)
        validations.append({
            "gameId": str(game["id"]),
            "outcomeProbabilitiesSum": sum(summary["sampleSize"] for summary in outcome_summaries.values()) / count,
            "maxBaselineReconstructionError": max_error,
        })
        spans = {}
        for team in teams:
            values = [outcome_summaries[o]["teams"][team]["probability"] for o in OUTCOMES
                      if outcome_summaries[o]["teams"][team]["probability"] is not None]
            if len(values) >= 2:
                spans[team] = max(values) - min(values)
        impact_team = max(spans, key=spans.get) if spans else None
        impact = spans[impact_team] if impact_team else None
        game_rows.append({
            "id": str(game["id"]),
            "weekIndex": int(game["weekIndex"]),
            "home": game["home"],
            "away": game["away"],
            "outcomeSampleSizes": {outcome: outcome_summaries[outcome]["sampleSize"] for outcome in OUTCOMES},
            "outcomes": {
                outcome: {
                    "sampleSize": outcome_summaries[outcome]["sampleSize"],
                    "teams": {
                        team: {
                            "sampleSize": outcome_summaries[outcome]["sampleSize"],
                            "playoffProbability": outcome_summaries[outcome]["teams"][team]["probability"],
                            "deltaVsBaseline": (
                                outcome_summaries[outcome]["teams"][team]["probability"] - playoff_counts[team] / count
                                if outcome_summaries[outcome]["teams"][team]["probability"] is not None else None
                            ),
                            "margin95": _wilson_margin(
                                outcome_summaries[outcome]["teams"][team]["probability"],
                                outcome_summaries[outcome]["sampleSize"],
                            ) if outcome_summaries[outcome]["teams"][team]["probability"] is not None else None,
                            "reliable": outcome_summaries[outcome]["sampleSize"] >= minimum,
                        }
                        for team in teams
                    },
                }
                for outcome in OUTCOMES
            },
            "maxTeamSwing": impact,
            "mostAffectedTeam": impact_team,
        })

    return {
        "feature": "rooting",
        "schemaVersion": 1,
        "snapshotId": cycle["snapshotId"],
        "seasonIndex": int(cycle["seasonIndex"]),
        "weekIndex": int(cycle["weekIndex"]),
        "sources": sources or [],
        "limitations": [
            "Это экспериментальная условная оценка по симуляциям действующей модели, а не новый прогноз модели.",
            "Силы команд и стартовые результаты зафиксированы снимком; сценарии не обновляют составы или модель между матчами.",
            "Force Win остаётся в официальном текущем балансе и посеве; несыгранные Force Win исключены из аналитической симуляции.",
            "Редкие исходы и сочетания имеют широкий интервал; при малой выборке вывод помечен как неточный.",
            "Модель оценивает выход в плей-офф и посев 1–7. Вероятности конкретных матчей и титула здесь не рассчитываются.",
        ],
        "simulation": {
            "seed": seed,
            "sampleSize": count,
            "minimumReliableSamples": minimum,
            "modelVersion": "performance-win70-sos30-v1",
            "confidenceMethod": "95% Wilson interval for a binomial estimate",
        },
        "teams": team_rows,
        "games": game_rows,
        "rows": conditional_rows,
        "validations": validations,
        "observations": observations,
    }


def build_report(root: Path, simulations: int = DEFAULT_SIMULATIONS, seed: int = 0) -> dict:
    root = Path(root).resolve()
    context = CycleContext.from_file(root / "docs/data/import_metadata.json", root)
    manifests = validate_snapshot(root, context)
    teams_info, games, sos, stats, rankings = load_model_inputs(root, context)
    scheduled_index = forecast_week(context) - 1
    upcoming = [game for game in games if not game["completed"] and not game["performance_excluded"]
                and game["week"] == scheduled_index
                and game["home"] in teams_info and game["away"] in teams_info]
    if not upcoming:
        upcoming = [game for game in games if not game["completed"] and not game["performance_excluded"]
                    and game["week"] >= scheduled_index
                    and game["home"] in teams_info and game["away"] in teams_info]
        if upcoming:
            next_week = min(game["week"] for game in upcoming)
            upcoming = [game for game in upcoming if game["week"] == next_week]
    target_week = upcoming[0]["week"] if upcoming else scheduled_index
    samples = run_shared_simulations(teams_info, games, stats, sos, rankings, target_week, simulations, seed)
    team_info = {
        name: {
            "conference": info["conference"],
            "division": info["division"],
            "currentRecord": f"{stats[name]['W']}-{stats[name]['L']}-{stats[name]['T']}",
        }
        for name, info in teams_info.items()
    }
    build = manifests["build"]
    perf = manifests["performance"]
    metadata = {
        "snapshotId": context.snapshot_id,
        "seasonIndex": context.csv_season_index,
        "weekIndex": target_week,
    }
    relevant_inputs = {item["path"]: item for item in json.loads(
        (root / "docs/data/import_metadata.json").read_text(encoding="utf-8")
    )["inputs"]}
    source_paths = ["MEGA_games.csv", "MEGA_teams.csv", "MEGA_rankings.csv", "mega_elo.csv"]
    sources = []
    for relative in source_paths:
        item = relevant_inputs.get(relative)
        sources.append({
            "path": relative,
            "sha256": item.get("canonicalSha256") if item else sha256_file(root / relative),
            "hashKind": "canonicalSha256" if item else "sha256",
        })
    sources.extend([
        {"path": "output/performance/teams.csv", "sha256": perf["outputHashes"]["output/performance/teams.csv"], "hashKind": "sha256"},
        {"path": "output/ranked_sos_by_conference.csv", "sha256": build["artifacts"]["output/ranked_sos_by_conference.csv"], "hashKind": "sha256"},
    ])
    for relative in MODEL_FILES:
        sources.append({"path": relative, "sha256": sha256_file(root / relative), "hashKind": "sha256"})
    report = build_report_data(
        cycle=metadata,
        team_info=team_info,
        games=[{"id": game["id"], "weekIndex": target_week, "home": game["home"], "away": game["away"]}
               for game in upcoming],
        samples=samples,
        seed=seed,
        sources=sources,
    )
    report["weekLabel"] = target_week + 1
    report["edition"] = context.edition
    report["seasonNumber"] = context.display_season
    report["calendarYear"] = context.calendar_year
    report["completedThroughWeek"] = context.completed_through_week
    report["nextScheduledWeek"] = forecast_week(context)
    return report



def write_preview(report: dict, output: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    assets = output / "assets" / "teams"
    assets.mkdir(parents=True, exist_ok=True)
    source_assets = ASSET_DIR / "teams"
    for logo in source_assets.glob("*.png"):
        shutil.copy2(logo, assets / logo.name)
    (output / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (output / "index.html").write_text(render_html(report), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    module_root = Path(__file__).resolve().parents[3]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=module_root)
    parser.add_argument("--out", type=Path, default=Path(".cache/preview/rooting"))
    parser.add_argument("--simulations", type=int, default=DEFAULT_SIMULATIONS)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args(argv)
    root = args.root.resolve()
    output = args.out if args.out.is_absolute() else root / args.out
    report = build_report(root, args.simulations, args.seed)
    write_preview(report, output)
    print(f"Rooting report: {output / 'index.html'}")
    print(f"JSON: {output / 'report.json'}")
    print(f"Snapshot: {report['snapshotId']} · Week {report['weekLabel']} · {report['simulation']['sampleSize']:,} simulations")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

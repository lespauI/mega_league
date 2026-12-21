"""Draft class re-evaluation from the current validated league snapshot.

The draft export does not include player IDs. A draft pick is joined to a
roster player by rookie year, round, and within-round pick, then the names are
checked. Only the roster ID is used as the player identity after that check.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import statistics
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from mega.inputs.cycle import CycleContext, canonical_input_sha256
from mega.inputs.evidence_bundle import verify_bundle


FEATURE = "draft"
SCHEMA_VERSION = 1
MIN_EXPECTATION_SAMPLE = 3
LATE_ROUND_START = 5
LATE_FIND_MIN_GAIN = 3

DEV_LABELS = {"0": "Normal", "1": "Star", "2": "Superstar", "3": "X-Factor"}
DEV_TIERS = {label.casefold(): tier for tier, label in ((0, "Normal"), (1, "Star"), (2, "Superstar"), (3, "X-Factor"))}


@dataclass(frozen=True)
class MetricSpec:
    key: str
    label: str
    dataset: str
    numerator: str
    denominator: str
    unit: str
    direction: str
    scale: float = 1.0


METRICS_BY_DATASET = {
    "passing": (
        MetricSpec("pass_yards_per_game", "Pass yards / game", "passing", "passTotalYds", "gamesPlayed", "yds/game", "higher"),
        MetricSpec("pass_tds_per_game", "Pass TD / game", "passing", "passTotalTDs", "gamesPlayed", "TD/game", "higher"),
        MetricSpec("pass_ints_per_game", "INT / game", "passing", "passTotalInts", "gamesPlayed", "INT/game", "lower"),
        MetricSpec("completion_pct", "Completion %", "passing", "passTotalComp", "passTotalAtt", "%", "higher", 100),
        MetricSpec("pass_yards_per_attempt", "Pass yards / attempt", "passing", "passTotalYds", "passTotalAtt", "yds/att", "higher"),
        MetricSpec("sacks_taken_per_game", "Sacks taken / game", "passing", "passTotalSacks", "gamesPlayed", "sacks/game", "lower"),
    ),
    "rushing": (
        MetricSpec("rush_yards_per_game", "Rush yards / game", "rushing", "rushTotalYds", "gamesPlayed", "yds/game", "higher"),
        MetricSpec("rush_tds_per_game", "Rush TD / game", "rushing", "rushTotalTDs", "gamesPlayed", "TD/game", "higher"),
        MetricSpec("rush_yards_per_attempt", "Rush yards / attempt", "rushing", "rushTotalYds", "rushTotalAtt", "yds/att", "higher"),
        MetricSpec("broken_tackles_per_game", "Broken tackles / game", "rushing", "rushTotalBrokenTackles", "gamesPlayed", "tackles/game", "higher"),
        MetricSpec("rush_fumbles_per_game", "Rush fumbles / game", "rushing", "rushTotalFum", "gamesPlayed", "fum/game", "lower"),
    ),
    "receiving": (
        MetricSpec("rec_yards_per_game", "Rec yards / game", "receiving", "recTotalYds", "gamesPlayed", "yds/game", "higher"),
        MetricSpec("catches_per_game", "Receptions / game", "receiving", "recTotalCatches", "gamesPlayed", "rec/game", "higher"),
        MetricSpec("rec_tds_per_game", "Rec TD / game", "receiving", "recTotalTDs", "gamesPlayed", "TD/game", "higher"),
        MetricSpec("yards_per_catch", "Yards / catch", "receiving", "recTotalYds", "recTotalCatches", "yds/catch", "higher"),
        MetricSpec("catch_pct", "Catch %", "receiving", "recTotalCatches", "recTotalCatches+recTotalDrops", "%", "higher", 100),
        MetricSpec("drops_per_game", "Drops / game", "receiving", "recTotalDrops", "gamesPlayed", "drops/game", "lower"),
    ),
    "defense": (
        MetricSpec("tackles_per_game", "Tackles / game", "defense", "defTotalTackles", "gamesPlayed", "tackles/game", "higher"),
        MetricSpec("def_sacks_per_game", "Sacks / game", "defense", "defTotalSacks", "gamesPlayed", "sacks/game", "higher"),
        MetricSpec("def_ints_per_game", "INT / game", "defense", "defTotalInts", "gamesPlayed", "INT/game", "higher"),
        MetricSpec("deflections_per_game", "Pass deflections / game", "defense", "defTotalDeflections", "gamesPlayed", "PD/game", "higher"),
        MetricSpec("forced_fumbles_per_game", "Forced fumbles / game", "defense", "defTotalForcedFum", "gamesPlayed", "FF/game", "higher"),
        MetricSpec("fumble_recoveries_per_game", "Fumble recoveries / game", "defense", "defTotalFumRec", "gamesPlayed", "FR/game", "higher"),
        MetricSpec("def_tds_per_game", "Defensive TD / game", "defense", "defTotalTDs", "gamesPlayed", "TD/game", "higher"),
    ),
    "kicking": (
        MetricSpec("fg_accuracy_pct", "FG accuracy", "kicking", "fGTotalMade", "fGTotalAtt", "%", "higher", 100),
        MetricSpec("fg_made_per_game", "FG made / game", "kicking", "fGTotalMade", "gamesPlayed", "FG/game", "higher"),
        MetricSpec("long_fg_accuracy_pct", "50+ yard FG accuracy", "kicking", "fGTotal50PlusMade", "fGTotal50PlusAtt", "%", "higher", 100),
        MetricSpec("xp_accuracy_pct", "XP accuracy", "kicking", "xPTotalMade", "xPTotalAtt", "%", "higher", 100),
    ),
    "punting": (
        MetricSpec("punt_net_yards_per_attempt", "Net punt yards / attempt", "punting", "puntTotalNetYds", "puntTotalAtt", "yds/punt", "higher"),
        MetricSpec("punts_inside20_per_game", "Punts inside 20 / game", "punting", "puntsTotalIn20", "gamesPlayed", "punts/game", "higher"),
        MetricSpec("punt_touchbacks_per_game", "Punt touchbacks / game", "punting", "puntTotalTBs", "gamesPlayed", "TB/game", "lower"),
        MetricSpec("blocked_punts_per_game", "Blocked punts / game", "punting", "puntsTotalBlocked", "gamesPlayed", "blocks/game", "lower"),
    ),
}

DEFENSIVE_POSITIONS = {
    "LE", "RE", "LEDGE", "REDGE", "DE", "DT", "MIKE", "SAM", "WILL", "MLB",
    "LOLB", "ROLB", "OLB", "LB", "CB", "FS", "SS", "S",
}
STAT_FIELDS = {
    "passing": {"gamesPlayed", "passTotalAtt", "passTotalComp", "passTotalInts", "passTotalSacks", "passTotalTDs", "passTotalYds"},
    "rushing": {"gamesPlayed", "rushTotalAtt", "rushTotalBrokenTackles", "rushTotalFum", "rushTotalTDs", "rushTotalYds"},
    "receiving": {"gamesPlayed", "recTotalCatches", "recTotalDrops", "recTotalTDs", "recTotalYds"},
    "defense": {"gamesPlayed", "defTotalTackles", "defTotalSacks", "defTotalInts", "defTotalDeflections", "defTotalForcedFum", "defTotalFumRec", "defTotalTDs"},
    "kicking": {"gamesPlayed", "fGTotalMade", "fGTotalAtt", "fGTotal50PlusMade", "fGTotal50PlusAtt", "xPTotalMade", "xPTotalAtt"},
    "punting": {"gamesPlayed", "puntTotalNetYds", "puntTotalAtt", "puntsTotalIn20", "puntTotalTBs", "puntsTotalBlocked"},
}


def _integer(value: Any) -> int | None:
    try:
        text = str(value).strip()
        return int(float(text)) if text else None
    except (TypeError, ValueError, OverflowError):
        return None


def _number(value: Any) -> float:
    text = str(value).strip()
    if not text:
        return 0.0
    try:
        number = float(text)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"Expected a numeric player stat, got {value!r}") from exc
    if not math.isfinite(number):
        raise ValueError(f"Expected a finite player stat, got {value!r}")
    return number


def _dev_tier(value: Any) -> int | None:
    text = str(value or "").strip()
    if not text:
        return None
    number = _integer(text)
    if number is not None and str(number) in DEV_LABELS:
        return number
    return DEV_TIERS.get(text.casefold())


def _dev_label(value: Any) -> str | None:
    tier = _dev_tier(value)
    return DEV_LABELS[str(tier)] if tier is not None else None


def _metrics_for_position(position: str | None) -> tuple[MetricSpec, ...]:
    pos = str(position or "").strip().upper()
    if pos == "QB":
        datasets = ("passing", "rushing")
    elif pos in {"HB", "RB", "FB"}:
        datasets = ("rushing", "receiving")
    elif pos in {"WR", "TE"}:
        datasets = ("receiving",)
    elif pos in DEFENSIVE_POSITIONS:
        datasets = ("defense",)
    elif pos == "K":
        datasets = ("kicking",)
    elif pos == "P":
        datasets = ("punting",)
    else:
        datasets = ()
    return tuple(metric for dataset in datasets for metric in METRICS_BY_DATASET[dataset])


def _aggregate_stat_rows(stat_rows: dict[str, list[dict[str, Any]]]) -> dict[str, dict[str, dict[str, Any]]]:
    """Sum season stat counts across team stints, keyed by stable rosterId."""
    result: dict[str, dict[str, dict[str, Any]]] = defaultdict(dict)
    for dataset, source_rows in stat_rows.items():
        if dataset not in STAT_FIELDS:
            raise ValueError(f"Unsupported stats dataset: {dataset}")
        per_player: dict[str, dict[str, Any]] = {}
        for source in source_rows:
            roster_id = str(source.get("player__rosterId") or "").strip()
            if not roster_id:
                continue
            target = per_player.setdefault(roster_id, {field: 0.0 for field in STAT_FIELDS[dataset]})
            target["teamStints"] = target.get("teamStints", 0) + 1
            for field in STAT_FIELDS[dataset]:
                target[field] += _number(source.get(field))
        for roster_id, values in per_player.items():
            result[roster_id][dataset] = values
    return result


def _metric_value(aggregate: dict[str, Any] | None, spec: MetricSpec) -> tuple[float | None, float | None, float | None, str | None]:
    if aggregate is None:
        return None, None, None, "no_stat_row"
    if spec.denominator == "recTotalCatches+recTotalDrops":
        denominator = aggregate["recTotalCatches"] + aggregate["recTotalDrops"]
    else:
        denominator = aggregate.get(spec.denominator, 0.0)
    numerator = aggregate.get(spec.numerator, 0.0)
    if denominator <= 0:
        return None, round(numerator, 2), round(denominator, 2), "no_attempts_or_games"
    return round(numerator / denominator * spec.scale, 2), round(numerator, 2), round(denominator, 2), None


def _name_key(value: Any) -> str:
    normalized = unicodedata.normalize("NFKC", str(value or "")).casefold()
    return "".join(character for character in normalized if character.isalnum())


def _read_csv(path: Path) -> list[dict[str, str]]:
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream, strict=True)
            if not reader.fieldnames:
                raise ValueError(f"CSV has no header: {path}")
            rows = []
            for line, row in enumerate(reader, 2):
                if None in row or any(value is None for value in row.values()):
                    raise ValueError(f"CSV row has the wrong number of fields: {path}:{line}")
                rows.append(row)
            return rows
    except (OSError, csv.Error) as exc:
        raise ValueError(f"Cannot read {path}: {exc}") from exc


def _player_name(player: dict[str, str]) -> str:
    return (player.get("fullName") or player.get("cleanName") or "").strip()


def _player_ovr(player: dict[str, str]) -> int | None:
    return _integer(player.get("playerBestOvr")) or _integer(player.get("playerSchemeOvr"))


def _draft_slot(row: dict[str, str]) -> tuple[int, int] | None:
    round_no, pick_no = _integer(row.get("Round")), _integer(row.get("Pick"))
    if round_no is None or pick_no is None or round_no < 1 or pick_no < 1:
        return None
    return round_no, pick_no


def _roster_slot(row: dict[str, str]) -> tuple[int, int] | None:
    round_no, pick_no = _integer(row.get("draftRound")), _integer(row.get("draftPick"))
    if round_no is None or pick_no is None or round_no < 1 or pick_no < 1:
        return None
    return round_no, pick_no


def _pick_number(round_no: int, pick_no: int) -> int:
    # This league's validated draft export has 32 picks in each round.
    return (round_no - 1) * 32 + pick_no


def _mean(values: list[int | float]) -> float | None:
    return round(statistics.fmean(values), 2) if values else None


def _expected_change(row: dict[str, Any], matched_rows: list[dict[str, Any]]) -> tuple[float | None, str | None, int]:
    """Leave-one-out OVR-growth baseline, preferring nearby picks at position."""
    others = [candidate for candidate in matched_rows if candidate["rowId"] != row["rowId"] and candidate["ovrChange"] is not None]
    same_position_nearby = [
        candidate for candidate in others
        if candidate["draftedPosition"] == row["draftedPosition"]
        and abs(candidate["overallPick"] - row["overallPick"]) <= 32
    ]
    same_position = [candidate for candidate in others if candidate["draftedPosition"] == row["draftedPosition"]]
    same_round = [candidate for candidate in others if candidate["round"] == row["round"]]
    for label, cohort in (
        ("position+pick±32", same_position_nearby),
        ("position", same_position),
        ("round", same_round),
        ("class", others),
    ):
        if len(cohort) >= MIN_EXPECTATION_SAMPLE:
            value = statistics.fmean(candidate["ovrChange"] for candidate in cohort)
            return round(value, 2), label, len(cohort)
    return None, None, len(others)


def build_report(
    draft_rows: list[dict[str, Any]],
    player_rows: list[dict[str, Any]],
    context: CycleContext,
    sources: list[dict[str, str]] | None = None,
    stats_rows: dict[str, list[dict[str, Any]]] | None = None,
) -> dict[str, Any]:
    """Build the JSON report using only records from the active draft class."""
    year = context.calendar_year
    year_drafts = [row for row in draft_rows if _integer(row.get("Year")) == year]
    rookies = [row for row in player_rows if _integer(row.get("rookieYear")) == year]
    stats_by_roster = _aggregate_stat_rows(stats_rows or {})
    all_roster_counts = Counter(str(row.get("rosterId") or "").strip() for row in player_rows if str(row.get("rosterId") or "").strip())

    roster_by_slot: dict[tuple[int, int], list[dict[str, Any]]] = defaultdict(list)
    for player in rookies:
        slot = _roster_slot(player)
        if slot:
            roster_by_slot[slot].append(player)
    draft_slot_counts = Counter(slot for row in year_drafts if (slot := _draft_slot(row)) is not None)
    id_counts = Counter(str(row.get("id") or "").strip() for row in rookies if str(row.get("id") or "").strip())

    rows: list[dict[str, Any]] = []
    linked_ids: set[str] = set()
    ordered_drafts = sorted(
        year_drafts,
        key=lambda item: (_integer(item.get("Round")) or 999, _integer(item.get("Pick")) or 999, str(item.get("Player") or "")),
    )
    for draft_index, draft in enumerate(ordered_drafts, 1):
        slot = _draft_slot(draft)
        round_no, pick_no = slot if slot else (None, None)
        row_id = f"draft:{year}:{round_no or 0}:{pick_no or 0}:{draft_index}"
        match = None
        link_status = "unmatched_pick"
        if slot and draft_slot_counts[slot] == 1:
            candidates = roster_by_slot.get(slot, [])
            if len(candidates) == 1:
                candidate = candidates[0]
                player_id = str(candidate.get("id") or "").strip()
                if not player_id or id_counts[player_id] != 1:
                    link_status = "ambiguous_player_id"
                elif not _name_key(draft.get("Player")) or _name_key(draft.get("Player")) != _name_key(_player_name(candidate)):
                    link_status = "name_mismatch"
                else:
                    match = candidate
                    linked_ids.add(player_id)
                    row_id = f"player:{player_id}"
                    link_status = "linked"
            elif len(candidates) > 1:
                link_status = "ambiguous_roster_slot"
        elif slot:
            link_status = "ambiguous_draft_slot"

        drafted_ovr = _integer(draft.get("Drafted OVR"))
        current_ovr = _player_ovr(match) if match else None
        ovr_change = current_ovr - drafted_ovr if current_ovr is not None and drafted_ovr is not None else None
        drafted_dev = _dev_label(draft.get("Drafted Dev"))
        current_dev = _dev_label(match.get("devTrait")) if match else None
        drafted_tier = _dev_tier(drafted_dev)
        current_tier = _dev_tier(current_dev)
        dev_change = current_tier - drafted_tier if current_tier is not None and drafted_tier is not None else None
        rows.append({
            "rowId": row_id,
            "playerId": str(match.get("id")).strip() if match else None,
            "rosterId": str(match.get("rosterId") or "").strip() or None if match else None,
            "name": _player_name(match) if match else str(draft.get("Player") or "").strip(),
            "round": round_no,
            "pick": pick_no,
            "overallPick": _pick_number(round_no, pick_no) if round_no and pick_no else None,
            "draftedTeam": str(draft.get("Drafted Team") or "").strip() or None,
            "currentTeam": str(match.get("team") or "").strip() or "FA" if match else None,
            "draftedPosition": str(draft.get("Drafted Position") or draft.get("Position") or "").strip() or None,
            "currentPosition": str(match.get("position") or "").strip() or None if match else None,
            "draftedOvr": drafted_ovr,
            "currentOvr": current_ovr,
            "exportCurrentOvr": _integer(draft.get("Current OVR")),
            "ovrChange": ovr_change,
            "draftedDev": drafted_dev,
            "currentDev": current_dev,
            "devChange": dev_change,
            "devStatus": "improved" if dev_change is not None and dev_change > 0 else "declined" if dev_change is not None and dev_change < 0 else "unchanged" if dev_change == 0 else "unknown",
            "linkStatus": link_status,
            "expectedChange": None,
            "changeVsExpected": None,
            "expectationBasis": None,
            "sampleSize": 0,
            "movedTeams": bool(
                match
                and str(draft.get("Drafted Team") or "").strip()
                and str(draft.get("Current Team") or "").strip()
                and _name_key(draft.get("Drafted Team")) != _name_key(draft.get("Current Team"))
            ),
        })

    matched_rows = [row for row in rows if row["linkStatus"] == "linked" and row["ovrChange"] is not None]
    for row in matched_rows:
        expected, basis, sample = _expected_change(row, matched_rows)
        row["expectedChange"] = expected
        row["changeVsExpected"] = round(row["ovrChange"] - expected, 2) if expected is not None else None
        row["expectationBasis"] = basis
        row["sampleSize"] = sample

    undrafted_rows: list[dict[str, Any]] = []
    unmatched_rookies = 0
    for player in rookies:
        player_id = str(player.get("id") or "").strip()
        if player_id in linked_ids:
            continue
        slot = _roster_slot(player)
        if slot:
            unmatched_rookies += 1
            continue
        if not player_id or id_counts[player_id] != 1:
            unmatched_rookies += 1
            continue
        undrafted_rows.append({
            "rowId": f"player:{player_id}",
            "playerId": player_id,
            "name": _player_name(player),
            "round": None,
            "pick": None,
            "overallPick": None,
            "draftedTeam": None,
            "currentTeam": str(player.get("team") or "").strip() or "FA",
            "draftedPosition": None,
            "currentPosition": str(player.get("position") or "").strip() or None,
            "draftedOvr": None,
            "currentOvr": _player_ovr(player),
            "exportCurrentOvr": None,
            "ovrChange": None,
            "draftedDev": None,
            "currentDev": _dev_label(player.get("devTrait")),
            "devChange": None,
            "devStatus": "unknown",
            "rosterId": str(player.get("rosterId") or "").strip() or None,
            "linkStatus": "undrafted",
            "expectedChange": None,
            "changeVsExpected": None,
            "expectationBasis": None,
            "sampleSize": 1,
            "movedTeams": False,
        })

    rows.extend(undrafted_rows)

    # Position baselines use all current roster players with recorded stats.
    # Each player contributes one per-game/rate value to an exact-position mean.
    position_values: dict[tuple[str, str], list[tuple[str, float]]] = defaultdict(list)
    position_specs: dict[str, dict[str, MetricSpec]] = defaultdict(dict)
    for player in player_rows:
        roster_id = str(player.get("rosterId") or "").strip()
        position = str(player.get("position") or "").strip().upper()
        if not roster_id or all_roster_counts[roster_id] != 1 or not position:
            continue
        by_dataset = stats_by_roster.get(roster_id, {})
        for spec in _metrics_for_position(position):
            position_specs[position][spec.key] = spec
            value, _, _, _ = _metric_value(by_dataset.get(spec.dataset), spec)
            if value is not None:
                position_values[(position, spec.key)].append((roster_id, value))

    position_metrics: list[dict[str, Any]] = []
    for position in sorted(position_specs):
        for spec in position_specs[position].values():
            peers = position_values.get((position, spec.key), [])
            position_metrics.append({
                "rowId": f"position:{position}:{spec.key}",
                "position": position,
                "metric": spec.key,
                "label": spec.label,
                "average": _mean([value for _, value in peers]),
                "sampleSize": len(peers),
                "unit": spec.unit,
                "direction": spec.direction,
            })

    for row in rows:
        roster_id = str(row.get("rosterId") or "").strip()
        position = str(row.get("currentPosition") or row.get("draftedPosition") or "").strip().upper()
        by_dataset = stats_by_roster.get(roster_id, {})
        row["statsCategories"] = sorted(by_dataset)
        row["statRows"] = len(by_dataset)
        row["impactMetrics"] = []
        row["impactPositive"] = 0
        row["impactNegative"] = 0
        row["impactCompared"] = 0
        for spec in _metrics_for_position(position):
            value, total, denominator, reason = _metric_value(by_dataset.get(spec.dataset), spec)
            peers = [
                peer_value for peer_id, peer_value in position_values.get((position, spec.key), [])
                if peer_id != roster_id
            ]
            position_average = _mean(peers)
            delta = round(value - position_average, 2) if value is not None and position_average is not None else None
            favorable = None
            if delta is not None:
                if abs(delta) >= 0.005:
                    favorable = delta > 0 if spec.direction == "higher" else delta < 0
                    row["impactPositive" if favorable else "impactNegative"] += 1
                row["impactCompared"] += 1
            row["impactMetrics"].append({
                "rowId": f"{row['rowId']}:metric:{spec.key}",
                "metric": spec.key,
                "label": spec.label,
                "value": value,
                "total": total,
                "denominator": denominator,
                "positionAverage": position_average,
                "deltaFromPositionMean": delta,
                "positionSampleSize": len(peers),
                "unit": spec.unit,
                "direction": spec.direction,
                "favorable": favorable,
                "reason": reason,
            })
        row["statStatus"] = "no_stat_rows" if not by_dataset else "measured" if row["impactCompared"] else "no_valid_opportunities"

    rows.sort(key=lambda row: (row["overallPick"] is None, row["overallPick"] or 9999, row["name"].casefold(), row["rowId"]))

    development: dict[str, Counter[str]] = defaultdict(Counter)
    for row in rows:
        position = str(row.get("currentPosition") or row.get("draftedPosition") or "?").strip().upper() or "?"
        development[position][row["devStatus"]] += 1
    development_by_position = [
        {
            "rowId": f"development:{position}",
            "position": position,
            "improved": counts["improved"],
            "unchanged": counts["unchanged"],
            "declined": counts["declined"],
            "unknown": counts["unknown"],
            "sampleSize": counts["improved"] + counts["unchanged"] + counts["declined"],
        }
        for position, counts in sorted(development.items())
    ]

    team_rows: list[dict[str, Any]] = []
    teams: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        if row["draftedTeam"]:
            teams[row["draftedTeam"]].append(row)
    for team, team_players in teams.items():
        linked = [row for row in team_players if row["linkStatus"] == "linked"]
        explained = [row for row in linked if row["changeVsExpected"] is not None]
        gains = [row["ovrChange"] for row in linked if row["ovrChange"] is not None]
        team_rows.append({
            "rowId": f"team:{team}",
            "team": team,
            "players": len(team_players),
            "linkedPlayers": len(linked),
            "averageOvrChange": _mean(gains),
            "totalOvrChange": round(sum(gains), 2) if gains else None,
            "aboveExpected": round(sum(row["changeVsExpected"] for row in explained), 2) if explained else None,
            "expectationCoverage": len(explained),
            "movedPlayers": sum(bool(row["movedTeams"]) for row in linked),
            "devImproved": sum(row["devStatus"] == "improved" for row in linked),
            "statAboveMeanPlayers": sum(row["impactPositive"] > 0 for row in linked),
            "statComparisons": sum(row["impactCompared"] for row in linked),
            "sampleSize": len(linked),
        })
    team_rows.sort(key=lambda row: (
        row["aboveExpected"] is None,
        -(row["aboveExpected"] or 0),
        -(row["averageOvrChange"] or 0),
        row["team"],
    ))
    for rank, row in enumerate(team_rows, 1):
        row["rank"] = rank

    rounds: list[dict[str, Any]] = []
    for round_no in range(1, max((_integer(row.get("Round")) or 0 for row in year_drafts), default=0) + 1):
        cohort = [row for row in matched_rows if row["round"] == round_no]
        gains = [row["ovrChange"] for row in cohort]
        rounds.append({
            "round": round_no,
            "averageOvrChange": _mean(gains),
            "players": len(cohort),
            "sampleSize": len(cohort),
        })

    redraft_pool = [row for row in matched_rows if row["currentOvr"] is not None]
    redraft_pool.sort(key=lambda row: (-row["currentOvr"], row["overallPick"], row["name"].casefold(), row["playerId"]))
    redraft_first_round = []
    for new_pick, row in enumerate(redraft_pool[:32], 1):
        redraft_first_round.append({
            "rowId": f"redraft:{new_pick}:{row['playerId']}",
            "alternativePick": new_pick,
            "playerId": row["playerId"],
            "name": row["name"],
            "currentOvr": row["currentOvr"],
            "actualOverallPick": row["overallPick"],
            "draftedTeam": row["draftedTeam"],
            "currentTeam": row["currentTeam"],
            "sampleSize": len(redraft_pool),
        })

    gains = [row["ovrChange"] for row in matched_rows if row["ovrChange"] is not None]
    completed = context.completed_through_week
    checkpoints = [
        {"week": week, "status": "captured" if completed >= week else "pending", "sampleSize": len(matched_rows) if completed >= week else 0}
        for week in (4, 8, 12, 18)
    ]
    export_mismatches = sum(
        1 for row in matched_rows
        if row["exportCurrentOvr"] is not None and row["currentOvr"] is not None and row["exportCurrentOvr"] != row["currentOvr"]
    )
    limitations = [
        "Изменение OVR, dev trait и игровая статистика — отдельные признаки; они не объединяются в общий взвешенный рейтинг.",
        "Ожидаемое изменение OVR — экспериментальная leave-one-out средняя по игрокам того же класса: сначала позиция в пределах 32 общих пиков, затем позиция, раунд и весь класс. Когорты могут быть малы.",
        "Позиционные средние считаются по всем игрокам текущего ростера с подходящей строкой статистики; сравнение игрока с его позицией исключает его собственное значение. n указывается отдельно для каждого показателя.",
        "Статистика — сезонные суммы из выгрузок, сложенные по rosterId через командные строки и переведённые в значения за матч через gamesPlayed. Это не игровые протоколы и не причинная оценка вклада.",
        "В исходных выгрузках нет индивидуальных показателей блокирования для OL и статистики возвратов; для таких ролей часть игрового вклада измерить нельзя.",
        "Снимок сравнивает только драфт 2027 года. Прошлые классы и динамика недель 8, 12 и 18 отсутствуют в текущем источнике.",
        "Связь драфта и игрока разрешается по году новичка, раунду и номеру пика, затем сверяется имя. Несовпавшим записям результат не приписывается.",
        "Порог поздней находки (5-й раунд или позже, прирост OVR не менее 3) выбран только для обзора и не означает, что другие выборы провалились.",
    ]
    if unmatched_rookies:
        limitations.append(f"Не удалось безопасно связать {unmatched_rookies} игрока(ов) класса; они исключены из оценки команд.")
    if export_mismatches:
        limitations.append(f"В {export_mismatches} связанных строках Current OVR из драфт-выгрузки расходится с OVR игрока в текущем ростере; расчёт использует ростер.")

    linked_players = [row for row in rows if row["linkStatus"] == "linked"]
    dev_counts = Counter(row["devStatus"] for row in linked_players)
    stat_categories = Counter(dataset for row in linked_players for dataset in row["statsCategories"])

    return {
        "feature": FEATURE,
        "schemaVersion": SCHEMA_VERSION,
        "snapshotId": context.snapshot_id,
        "seasonIndex": context.csv_season_index,
        "weekIndex": context.export_week_index,
        "period": {
            "edition": context.edition,
            "season": context.display_season,
            "year": year,
            "completedThroughWeek": completed,
            "label": f"Madden 27 · сезон {context.display_season} · данные на неделю {context.export_week_index + 1}",
        },
        "sources": sources or [],
        "limitations": limitations,
        "summary": {
            "draftedPicks": len(year_drafts),
            "linkedPlayers": len(matched_rows),
            "undraftedRookies": len(undrafted_rows),
            "unmatchedDraftPicks": sum(row["linkStatus"] != "linked" for row in rows if row["round"] is not None),
            "unmatchedRookies": unmatched_rookies,
            "unmatchedRecords": unmatched_rookies + sum(row["linkStatus"] != "linked" for row in rows if row["round"] is not None),
            "averageOvrChange": _mean(gains),
            "positiveOvrChange": sum(gain > 0 for gain in gains),
            "negativeOvrChange": sum(gain < 0 for gain in gains),
            "devImproved": dev_counts["improved"],
            "devUnchanged": dev_counts["unchanged"],
            "devDeclined": dev_counts["declined"],
            "devUnknown": dev_counts["unknown"],
            "playersWithStats": sum(row["statRows"] > 0 for row in linked_players),
            "playersWithoutStats": sum(row["statRows"] == 0 for row in linked_players),
            "playersAbovePositionMean": sum(row["impactPositive"] > 0 for row in linked_players),
            "playersWithNoOvrGainButAboveAverageStats": sum(row["ovrChange"] is not None and row["ovrChange"] <= 0 and row["impactPositive"] > 0 for row in linked_players),
            "statsByDataset": dict(sorted(stat_categories.items())),
            "completedCheckpoints": [item["week"] for item in checkpoints if item["status"] == "captured"],
            "lateFindThreshold": {"roundFrom": LATE_ROUND_START, "minimumOvrChange": LATE_FIND_MIN_GAIN},
        },
        "rows": rows,
        "teams": team_rows,
        "rounds": rounds,
        "positionMetrics": position_metrics,
        "developmentByPosition": development_by_position,
        "lateFinds": [row for row in rows if row["linkStatus"] == "linked" and row["round"] >= LATE_ROUND_START and row["ovrChange"] is not None and row["ovrChange"] >= LATE_FIND_MIN_GAIN],
        "undrafted": undrafted_rows,
        "redraftFirstRound": redraft_first_round,
        "checkpoints": checkpoints,
    }


def load_report(root: Path) -> dict[str, Any]:
    """Validate the active snapshot, then load draft, roster, and stat inputs."""
    root = Path(root).resolve()
    metadata_path = root / "docs" / "data" / "import_metadata.json"
    context = CycleContext.from_file(metadata_path, root)
    performance_manifest_path = root / "output" / "performance" / "manifest.json"
    policy_path = root / "spec" / "performance_policy.json"
    evidence_manifest_path = root / "data" / "performance_evidence" / "manifest.json"
    try:
        performance = json.loads(performance_manifest_path.read_text(encoding="utf-8"))
        if performance.get("complete") is not True or int(performance.get("csvSeasonIndex", -1)) != context.csv_season_index:
            raise ValueError("Performance manifest is incomplete or belongs to another season")
        for relative, expected in performance.get("inputHashes", {}).items():
            path = root / relative
            actual = hashlib.sha256(path.read_bytes()).hexdigest()
            if actual != expected:
                raise ValueError(f"Performance manifest is stale for {relative}")
        if hashlib.sha256(policy_path.read_bytes()).hexdigest() != performance.get("policyHash"):
            raise ValueError("Performance policy hash differs from the active manifest")
        if hashlib.sha256(evidence_manifest_path.read_bytes()).hexdigest() != performance.get("evidenceManifestHash"):
            raise ValueError("Performance evidence manifest hash differs from the active manifest")
        verify_bundle(root)
    except (OSError, json.JSONDecodeError, TypeError) as exc:
        raise ValueError(f"Cannot validate the active performance manifest: {exc}") from exc

    performance_manifest_hash = hashlib.sha256(performance_manifest_path.read_bytes()).hexdigest()
    draft_path = root / "MEGA_draft.csv"
    players_path = root / "MEGA_players.csv"
    required_headers = {
        draft_path: {"Year", "Round", "Pick", "Player", "Drafted Position", "Drafted Team", "Drafted OVR", "Current OVR"},
        players_path: {"id", "rosterId", "rookieYear", "draftRound", "draftPick", "fullName", "team", "position", "playerBestOvr", "playerSchemeOvr", "devTrait"},
    }
    input_rows = {}
    sources = []
    for path, required in required_headers.items():
        rows = _read_csv(path)
        with path.open("r", encoding="utf-8-sig", newline="") as stream:
            actual_headers = set(csv.DictReader(stream).fieldnames or [])
        missing = sorted(required - actual_headers)
        if missing:
            raise ValueError(f"{path.name} is missing required columns: {', '.join(missing)}")
        input_rows[path.name] = rows
        sources.append({"path": path.name, "sha256": canonical_input_sha256(path.read_bytes())})

    sources.extend([
        {"path": "output/performance/manifest.json", "sha256": performance_manifest_hash},
        {"path": "data/performance_evidence/manifest.json", "sha256": hashlib.sha256(evidence_manifest_path.read_bytes()).hexdigest()},
    ])

    stats_rows: dict[str, list[dict[str, str]]] = {}
    filtered_datasets: list[str] = []
    raw_safe_datasets: list[str] = []
    for dataset, required in STAT_FIELDS.items():
        path = root / f"MEGA_{dataset}.csv"
        raw_rows = _read_csv(path)
        with path.open("r", encoding="utf-8-sig", newline="") as stream:
            actual_headers = set(csv.DictReader(stream).fieldnames or [])
        missing = sorted((required | {"player__rosterId", "team__displayName"}) - actual_headers)
        if missing:
            raise ValueError(f"{path.name} is missing required columns: {', '.join(missing)}")
        effective = root / ".cache" / "performance" / "inputs" / path.name
        effective_relative = effective.relative_to(root).as_posix()
        expected_effective = performance.get("outputHashes", {}).get(effective_relative)
        if effective.is_file():
            effective_hash = hashlib.sha256(effective.read_bytes()).hexdigest()
            if not expected_effective or effective_hash != expected_effective:
                raise ValueError(f"Filtered performance input hash mismatch: {effective_relative}")
            rows = _read_csv(effective)
            filtered_datasets.append(dataset)
            sources.append({"path": effective_relative, "sha256": effective_hash})
        else:
            if int(performance.get("excludedGames", -1)) != 0 or performance.get("tradeCorrections"):
                raise ValueError("Force Win or trade-adjusted player stats require the validated filtered cache; rebuild the offline performance inputs")
            # With no excluded games or trade corrections, the validated raw
            # season CSV contains the same counts as the filtered performance input.
            rows = raw_rows
            raw_safe_datasets.append(dataset)
            sources.append({
                "path": f"{path.name} (validated policy result: 0 Force Win exclusions, 0 trade corrections)",
                "sha256": canonical_input_sha256(path.read_bytes()),
            })
        stats_rows[dataset] = rows

    report = build_report(
        input_rows["MEGA_draft.csv"], input_rows["MEGA_players.csv"], context, sources, stats_rows
    )
    report["performanceProvenance"] = {
        "excludedForceWinGames": int(performance.get("excludedGames", 0)),
        "tradeCorrections": len(performance.get("tradeCorrections", [])),
        "filteredCacheDatasets": filtered_datasets,
        "rawWithVerifiedZeroExclusionsDatasets": raw_safe_datasets,
    }
    report["limitations"].append(
        f"Force Win-контракт проверен по output/performance/manifest.json: исключено матчей {report['performanceProvenance']['excludedForceWinGames']}, trade corrections {report['performanceProvenance']['tradeCorrections']}."
    )
    return report

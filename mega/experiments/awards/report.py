"""Weekly awards computed from the current snapshot and verified game evidence."""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path
from typing import Any

from mega.experiments import ASSET_DIR
from mega.inputs.cycle import CycleContext, canonical_input_sha256
from mega.inputs.evidence_bundle import evidence_source, verify_bundle
from mega.inputs.games import flag, is_force_win


STATUS_COMPLETE = {"2", "3"}
TEAM_LOGOS = {
    "49ers": "sf", "Bears": "chi", "Bengals": "cin", "Bills": "buf",
    "Broncos": "den", "Browns": "cle", "Buccaneers": "tb", "Cardinals": "az",
    "Chargers": "lac", "Chiefs": "kc", "Colts": "ind", "Commanders": "was",
    "Cowboys": "dal", "Dolphins": "mia", "Eagles": "phi", "Falcons": "atl",
    "Giants": "nyg", "Jaguars": "jax", "Jets": "nyj", "Lions": "det",
    "Packers": "gb", "Panthers": "car", "Patriots": "ne", "Raiders": "lv",
    "Rams": "lar", "Ravens": "bal", "Saints": "no", "Seahawks": "sea",
    "Steelers": "pit", "Texans": "hou", "Titans": "ten", "Vikings": "min",
}
OFFENSE_FIELDS = {
    "passAtt", "passComp", "passYds", "passTDs", "passInts", "passSacks",
    "rushAtt", "rushYds", "rushTDs", "rushFum", "recCatches", "recYds",
    "recTDs", "recDrops",
}
DEFENSE_FIELDS = {
    "defTotalTackles", "defSacks", "defInts", "defForcedFum", "defFumRec",
    "defDeflections", "defTDs", "defSafeties",
}


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as source:
        return list(csv.DictReader(source, strict=True))


def _number(value: Any) -> float | None:
    if value is None or str(value).strip() == "":
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _integer(row: dict[str, Any], key: str, default: int = 0) -> int:
    number = _number(row.get(key))
    return int(number) if number is not None else default


def _completed(game: dict[str, Any]) -> bool:
    return str(game.get("status", "")).strip() in STATUS_COMPLETE


def _game_id(game: dict[str, Any]) -> str:
    return str(game.get("id", "")).strip()


def _week_label(stage_index: int, week_index: int) -> str:
    if stage_index == 1 and week_index >= 18:
        return f"Плей-офф · раунд {week_index - 17}"
    return f"Неделя {week_index + 1}"


def _game_view(game: dict[str, Any]) -> dict[str, Any]:
    home_score = _integer(game, "homeScore")
    away_score = _integer(game, "awayScore")
    if home_score > away_score:
        result = f"{game.get('homeTeam', 'Хозяева')} победили"
    elif away_score > home_score:
        result = f"{game.get('awayTeam', 'Гости')} победили"
    else:
        result = "Ничья"
    return {
        "id": _game_id(game),
        "homeTeam": str(game.get("homeTeam", "")),
        "awayTeam": str(game.get("awayTeam", "")),
        "homeScore": home_score,
        "awayScore": away_score,
        "score": f"{home_score}–{away_score}",
        "result": result,
    }


def _validate_snapshot(root: Path) -> tuple[CycleContext, dict[str, Any]]:
    context = CycleContext.from_file(root / "docs/data/import_metadata.json", root)
    manifest = verify_bundle(root)
    if manifest.get("snapshotId") != context.snapshot_id:
        raise ValueError("Performance evidence snapshot does not match import metadata")

    # CycleContext validates all import files, including players, users and ELO.
    # The performance manifest separately binds game evidence to its game export
    # and import metadata snapshot.
    required = ("MEGA_games.csv", "docs/data/import_metadata.json")
    recorded = manifest.get("inputHashes", {})
    for name in required:
        expected = recorded.get(name)
        if not expected:
            raise ValueError(f"Evidence manifest does not declare the hash for {name}")
        actual = canonical_input_sha256((root / name).read_bytes())
        if actual != expected:
            raise ValueError(f"Evidence inputs are stale for {name}")
    return context, manifest


def load_inputs(root: str | Path) -> dict[str, Any]:
    """Load only validated current-cycle files and hash-checked game protocols."""
    root = Path(root).resolve()
    context, evidence_manifest = _validate_snapshot(root)
    metadata = json.loads((root / "docs/data/import_metadata.json").read_text(encoding="utf-8"))
    evidence_dir = evidence_source(root)
    evidence_by_game: dict[str, dict[str, Any]] = {}
    for path in sorted((evidence_dir / "games").glob("*.json")):
        evidence = json.loads(path.read_text(encoding="utf-8"))
        game_id = str(evidence.get("game", {}).get("pk", "")).strip()
        if not game_id or game_id != path.stem:
            raise ValueError(f"Performance evidence id does not match filename: {path.name}")
        if game_id in evidence_by_game:
            raise ValueError(f"Duplicate performance evidence for game {game_id}")
        evidence_by_game[game_id] = evidence

    players: dict[str, dict[str, Any]] = {}
    for row in _read_csv(root / "MEGA_players.csv"):
        player_id = str(row.get("rosterId") or row.get("id") or "").strip()
        if player_id:
            players[player_id] = row

    users = {
        str(row.get("Team", "")).strip(): str(row.get("GM", "")).strip()
        for row in _read_csv(root / "MEGA_users.csv")
        if str(row.get("Team", "")).strip() and (row.get("neonsportzUserName") or "").strip()
    }

    elo_column = f"Week {context.elo_source_week}+"
    elo: dict[str, float] = {}
    for row in _read_csv(root / "mega_elo.csv"):
        team = str(row.get("Team", "")).strip()
        rating = _number(row.get(elo_column))
        if team and rating is not None:
            elo[team] = rating

    return {
        "root": root,
        "context": context,
        "stageIndex": int(metadata.get("exportStageIndex", 1)),
        "manifest": evidence_manifest,
        "games": _read_csv(root / "MEGA_games.csv"),
        "evidence": evidence_by_game,
        "players": players,
        "users": users,
        "elo": elo,
        "eloColumn": elo_column,
    }


def _player_rows(game: dict[str, Any], evidence: dict[str, Any]) -> list[dict[str, Any]]:
    game_id = _game_id(game)
    rows: list[dict[str, Any]] = []
    for side in ("home", "away"):
        side_data = evidence.get("sides", {}).get(side, {})
        team = str(side_data.get("team") or game.get(f"{side}Team", "")).strip()
        player_map = side_data.get("players", {})
        if not isinstance(player_map, dict):
            continue
        for stat in player_map.values():
            if not isinstance(stat, dict):
                continue
            if flag(stat.get("game_is_superseded", False)):
                continue
            if str(stat.get("game", game_id)) != game_id:
                continue
            if str(stat.get("seasonIndex", "")) != str(game.get("seasonIndex", "")):
                continue
            if str(stat.get("stageIndex", "")) != str(game.get("stageIndex", "")):
                continue
            if str(stat.get("weekIndex", "")) != str(game.get("weekIndex", "")):
                continue
            player_id = str(stat.get("playerId") or stat.get("id") or "").strip()
            rows.append({
                "id": player_id,
                "name": str(stat.get("playerName") or player_id or "Игрок без имени").strip(),
                "position": str(stat.get("position") or "—").strip(),
                "team": team,
                "stat": stat,
                "game": _game_view(game),
            })
    return rows


def _candidate_id(kind: str, identity: str, game_id: str) -> str:
    return f"{kind}:{identity or 'unknown'}@{game_id}"


def _team_candidate(team: str, game: dict[str, Any], value: float, stat_label: str,
                    *, name: str | None = None, gm: str = "") -> dict[str, Any]:
    view = _game_view(game)
    return {
        "id": _candidate_id("team", team, view["id"]),
        "name": name or team,
        "team": team,
        "logoSlug": TEAM_LOGOS.get(team),
        "gm": gm or None,
        "position": None,
        "value": value,
        "statLabel": stat_label,
        "game": view,
    }


def _player_candidate(player: dict[str, Any], game: dict[str, Any], value: float,
                      stat_label: str) -> dict[str, Any]:
    view = _game_view(game)
    return {
        "id": _candidate_id("player", player["id"], view["id"]),
        "playerId": player["id"],
        "name": player["name"],
        "team": player["team"],
        "logoSlug": TEAM_LOGOS.get(player["team"]),
        "position": player["position"],
        "value": value,
        "statLabel": stat_label,
        "game": view,
    }


def _rounded(value: float | None) -> float | None:
    return round(value, 2) if value is not None else None


def _award(award_id: str, title: str, category: str, rule: str,
           candidates: list[dict[str, Any]], *, ascending: bool = False,
           unit: str = "", sample_size: int | None = None,
           unavailable_reason: str | None = None, positive_only: bool = False) -> dict[str, Any]:
    valid = [item for item in candidates if item.get("value") is not None]
    if positive_only:
        valid = [item for item in valid if item["value"] > 0]
    ordered = sorted(valid, key=lambda item: (item["value"], item["id"]), reverse=not ascending)
    effective_sample = len(valid) if sample_size is None else sample_size
    if not ordered:
        return {
            "id": award_id,
            "title": title,
            "category": category,
            "rule": rule,
            "statistic": {"label": unit, "value": None, "unit": unit},
            "sampleSize": effective_sample,
            "winners": [],
            "contenders": [],
            "unavailableReason": unavailable_reason or "В выбранной выборке нет подходящих данных.",
        }

    best = ordered[0]["value"]
    tied = [item for item in ordered if math.isclose(item["value"], best, rel_tol=0, abs_tol=1e-9)]
    shown = ordered[:max(3, len(tied))]

    def public(item: dict[str, Any]) -> dict[str, Any]:
        result = {key: value for key, value in item.items() if key != "value"}
        result["value"] = _rounded(item["value"])
        return result

    return {
        "id": award_id,
        "title": title,
        "category": category,
        "rule": rule,
        "statistic": {"label": unit, "value": _rounded(best), "unit": unit},
        "sampleSize": effective_sample,
        "winners": [public(item) for item in tied],
        "contenders": [public(item) for item in shown],
        "unavailableReason": None,
    }


def _team_gm(team: str, users: dict[str, str]) -> str:
    return users.get(team, "")


def _elo_win_probability(team: str, opponent: str, elo: dict[str, float]) -> float | None:
    if team not in elo or opponent not in elo:
        return None
    exponent = (elo[opponent] - elo[team]) / 400.0
    return 1.0 / (1.0 + math.pow(10.0, exponent))


def _verified_players(box_games, evidence_by_game):
    all_players: list[dict[str, Any]] = []
    for game in box_games:
        evidence = evidence_by_game[_game_id(game)]
        if str(evidence.get("game", {}).get("pk")) != _game_id(game):
            raise ValueError(f"Game evidence does not match MEGA_games.csv id {_game_id(game)}")
        if str(evidence.get("game", {}).get("seasonIndex")) != str(game.get("seasonIndex")):
            raise ValueError(f"Game evidence season mismatch for game {_game_id(game)}")
        if str(evidence.get("game", {}).get("stageIndex")) != str(game.get("stageIndex")):
            raise ValueError(f"Game evidence stage mismatch for game {_game_id(game)}")
        if str(evidence.get("game", {}).get("weekIndex")) != str(game.get("weekIndex")):
            raise ValueError(f"Game evidence week mismatch for game {_game_id(game)}")
        if flag(evidence.get("game", {}).get("is_superseded", False)):
            continue
        all_players.extend(_player_rows(game, evidence))

    return all_players


def weekly_performances(inputs, report):
    """Attach game-specific lines for the newspaper without altering award scores."""
    from .backtest import compare
    picks = {(week-1, side): (ranked[:1], [rookie] if rookie else [], others)
             for week, side, _, ranked, rookie, others in compare(inputs)}
    fields = sorted(OFFENSE_FIELDS | DEFENSE_FIELDS | {
        "defIntReturnYds", "fGAtt", "fGMade", "xPAtt", "xPMade",
        "puntAtt", "puntNetYds", "puntsIn20", "kickoffAtt", "kickoffTBs",
    })
    result = {}
    for week in report["weeks"]:
        games = [g for g in inputs["games"]
                 if _integer(g, "seasonIndex", -1) == report["seasonIndex"]
                 and _integer(g, "stageIndex", -1) == report["stageIndex"]
                 and _integer(g, "weekIndex", -1) == week["weekIndex"]
                 and _completed(g) and not flag(g.get("is_superseded", False))
                 and not is_force_win(g) and _game_id(g) in inputs["evidence"]]
        wanted = {p["id"] for award in week["rows"] for p in award["winners"] if p.get("playerId")}
        lines, lowest, anti = {}, 0, []
        appearances = []
        candidates = {}
        for player in _verified_players(games, inputs["evidence"]):
            stat = player["stat"]
            game = player["game"]
            key = _candidate_id("player", player["id"], game["id"])
            # Keep zero-point appearances and the club at the time of the game.
            if key in lines:
                raise ValueError(f"Duplicate player game line: {key}")
            lines[key] = {field: value for field in fields
                          if (value := _number(stat.get(field))) is not None}
            appearances.append({"id": key, "playerId": player["id"], "name": player["name"], "team": player["team"],
                                "position": player["position"], "game": game})
            score = _number(stat.get("fantasy_points"))
            if score is not None and score > 0:
                candidates[key] = {"id": key, "name": player["name"], "team": player["team"],
                                   "position": player["position"], "playerId": player["id"], "game": game}
            elif score is not None and score < 0 and score <= lowest:
                if score < lowest:
                    lowest, anti = score, []
                anti.append({"id": key, "name": player["name"], "team": player["team"],
                             "position": player["position"], "playerId": player["id"], "game": game})
        heroes = {}
        for side in ("offense", "defense"):
            groups = picks.get((week["weekIndex"], side), ([], [], []))
            heroes[side] = {}
            for label, players in zip(("mvp", "rookie", "others"), groups):
                keys = [_candidate_id("player", p["id"], p["game"]) for p in players]
                heroes[side][label] = [candidates[key] for key in keys]
                wanted.update(keys)
        keep = wanted | {p["id"] for p in anti}
        if missing := keep - lines.keys():
            raise ValueError(f"Missing award game statistics: {sorted(missing)}")
        result[week["weekIndex"]] = {"lines": lines, "appearances": appearances,
                                     "heroes": heroes, "anti": sorted(anti, key=lambda p: p["id"])}
    return result


def _build_week_rows(week_games: list[dict[str, Any]], evidence_by_game: dict[str, dict[str, Any]],
                     players: dict[str, dict[str, Any]], users: dict[str, str],
                     elo: dict[str, float]) -> tuple[list[dict[str, Any]], dict[str, int]]:
    completed = [game for game in week_games if _completed(game) and not is_force_win(game)]
    box_games = [game for game in completed if _game_id(game) in evidence_by_game]
    missing_box = len(completed) - len(box_games)

    all_players = _verified_players(box_games, evidence_by_game)

    fantasy_players: list[dict[str, Any]] = []
    offense_players: list[dict[str, Any]] = []
    defense_players: list[dict[str, Any]] = []
    team_box: list[dict[str, Any]] = []
    for game in box_games:
        game_id = _game_id(game)
        evidence = evidence_by_game[game_id]
        for side in ("home", "away"):
            side_data = evidence.get("sides", {}).get(side, {})
            team = str(side_data.get("team") or game.get(f"{side}Team", "")).strip()
            rows = [player for player in all_players if player["game"]["id"] == game_id and player["team"] == team]
            turnover = sum((_number(p["stat"].get("passInts")) or 0) + (_number(p["stat"].get("rushFum")) or 0) for p in rows)
            sacks_allowed = sum((_number(p["stat"].get("passSacks")) or 0) for p in rows)
            punts = sum((_number(p["stat"].get("puntAtt")) or 0) for p in rows)
            gm = _team_gm(team, users)
            team_box.append({
                "game": game,
                "team": team,
                "opponent": str(game.get("awayTeam" if side == "home" else "homeTeam", "")),
                "players": rows,
                "turnovers": turnover,
                "sacksAllowed": sacks_allowed,
                "punts": punts,
                "gm": gm,
            })
            for player in rows:
                stat = player["stat"]
                fantasy = _number(stat.get("fantasy_points"))
                if fantasy is not None:
                    player["fantasy"] = fantasy
                    fantasy_players.append(player)
                if any(field in stat for field in OFFENSE_FIELDS):
                    offense_players.append(player)
                if any(field in stat for field in DEFENSE_FIELDS):
                    defense_players.append(player)

    mvp = [
        _player_candidate(player, _find_game(week_games, player["game"]["id"]), player["fantasy"],
                          "фэнтези-очки NeonSportz")
        for player in fantasy_players if "fantasy" in player
    ]
    offense = [
        _player_candidate(player, _find_game(week_games, player["game"]["id"]), player["fantasy"],
                          "фэнтези-очки NeonSportz")
        for player in offense_players if "fantasy" in player
    ]
    defense = [
        _player_candidate(player, _find_game(week_games, player["game"]["id"]), player["fantasy"],
                          "фэнтези-очки NeonSportz")
        for player in defense_players if "fantasy" in player
    ]
    rookie = []
    for player in fantasy_players:
        details = players.get(player["id"], {})
        years_pro = _number(details.get("yearsPro"))
        if years_pro == 0:
            rookie.append(_player_candidate(
                player, _find_game(week_games, player["game"]["id"]), player["fantasy"],
                "фэнтези-очки NeonSportz",
            ))

    gm_candidates: list[dict[str, Any]] = []
    best_game: list[dict[str, Any]] = []
    upset: list[dict[str, Any]] = []
    upset_sample = 0
    losses: list[dict[str, Any]] = []
    defense_teams: list[dict[str, Any]] = []
    blowouts: list[dict[str, Any]] = []
    for game in completed:
        home, away = _game_view(game), _game_view(game)
        hs, aws = home["homeScore"], away["awayScore"]
        margin = abs(hs - aws)
        best_game.append({
            "id": _candidate_id("game", _game_id(game), _game_id(game)),
            "name": f"{game.get('homeTeam', '')} — {game.get('awayTeam', '')}",
            "team": None,
            "position": None,
            "value": margin,
            "statLabel": "разница в счёте",
            "game": _game_view(game),
        })
        defense_teams.extend((
            _team_candidate(str(game.get("homeTeam", "")), game, aws, "очков пропущено сопернику"),
            _team_candidate(str(game.get("awayTeam", "")), game, hs, "очков пропущено сопернику"),
        ))
        if hs == aws:
            continue

        winner = str(game.get("homeTeam", "")) if hs > aws else str(game.get("awayTeam", ""))
        loser = str(game.get("awayTeam", "")) if hs > aws else str(game.get("homeTeam", ""))
        winning_score = max(hs, aws)
        losing_score = min(hs, aws)
        gm = _team_gm(winner, users)
        if gm:
            gm_candidates.append(_team_candidate(
                winner, game, margin, "разница очков в победе", name=gm, gm=gm,
            ))
        blowouts.append(_team_candidate(winner, game, margin, "разница очков в победе"))
        losses.append(_team_candidate(loser, game, margin, "разница очков в поражении", name=loser,
                                      gm=_team_gm(loser, users)))

        winner_probability = _elo_win_probability(winner, loser, elo)
        if winner_probability is not None:
            upset_sample += 1
            if winner_probability < 0.5:
                upset.append(_team_candidate(
                    winner, game, (1.0 - winner_probability) * 100.0,
                    "предматчевая вероятность победы андердога: "
                    f"{winner_probability * 100:.1f}%",
                    name=winner, gm=_team_gm(winner, users),
                ))
                upset[-1]["pregameWinProbabilityPct"] = _rounded(winner_probability * 100.0)

    turnovers = [
        _team_candidate(row["team"], row["game"], row["turnovers"], "потери мяча (INT + fumble)",
                        name=row["team"], gm=row["gm"])
        for row in team_box
    ]
    sacks_allowed = [
        _team_candidate(row["team"], row["game"], row["sacksAllowed"], "сэки, полученные нападением",
                        name=row["team"], gm=row["gm"])
        for row in team_box
    ]
    sacks = []
    for player in defense_players:
        value = _number(player["stat"].get("defSacks"))
        if value is not None:
            sacks.append(_player_candidate(player, _find_game(week_games, player["game"]["id"]), value,
                                           "сэки в протоколе матча"))

    dependence: list[dict[str, Any]] = []
    for row in team_box:
        scoring = [p for p in row["players"] if p in offense_players and _number(p["stat"].get("fantasy_points")) is not None]
        positive_total = sum(max(0.0, _number(player["stat"].get("fantasy_points")) or 0.0) for player in scoring)
        if positive_total <= 0 or not scoring:
            continue
        leader = max(scoring, key=lambda player: (_number(player["stat"].get("fantasy_points")) or 0.0, player["id"]))
        share = max(0.0, _number(leader["stat"].get("fantasy_points")) or 0.0) / positive_total * 100.0
        candidate = _player_candidate(leader, row["game"], share, "доля лидера в положительных очках нападения")
        candidate["teamFantasyPoints"] = _rounded(positive_total)
        candidate["leaderFantasyPoints"] = _rounded(_number(leader["stat"].get("fantasy_points")))
        dependence.append(candidate)

    punts = [
        _team_candidate(row["team"], row["game"], row["punts"], "панты команды",
                        name=row["team"], gm=row["gm"])
        for row in team_box
    ]

    rows = [
        _award("mvp", "MVP недели", "main",
               "Максимум фэнтези-очков NeonSportz среди игроков с записанным игровым протоколом. Это метрика протокола, не голосование.",
               mvp, unit="фэнтези-очков", unavailable_reason="В игровых протоколах нет фэнтези-очков."),
        _award("offense", "Нападение недели", "main",
               "Максимум фэнтези-очков NeonSportz среди игроков с пасовыми, выносными или принимающими действиями.",
               offense, unit="фэнтези-очков", unavailable_reason="В выбранной неделе нет подходящих атакующих протоколов."),
        _award("defense-player", "Защита недели", "main",
               "Максимум фэнтези-очков NeonSportz среди игроков с защитными действиями в протоколе матча.",
               defense, unit="фэнтези-очков",
               unavailable_reason="В выбранной неделе нет защитных игровых протоколов с fantasy_points."),
        _award("rookie", "Новичок недели", "main",
               "Максимум фэнтези-очков NeonSportz среди игроков, у которых в текущем составе yearsPro = 0.",
               rookie, unit="фэнтези-очков",
               unavailable_reason="Для игроков недели не найдены подтверждённые yearsPro = 0 в MEGA_players.csv."),
        _award("gm", "GM недели", "main",
               "GM победившей команды с самой крупной разницей очков. Связь с GM берётся из MEGA_users.csv.",
               gm_candidates, unit="разница очков", unavailable_reason="Нет побед или сопоставленного GM."),
        _award("upset", "Сенсация недели", "main",
               "Экспериментальная оценка: победа андердога с наименьшей вероятностью до матча по формуле Elo P = 1 / (1 + 10^((ELO соперника − ELO команды) / 400)); используется объявленная стартовая Week 0+.",
               upset, unit="неожиданность · %", sample_size=upset_sample,
               unavailable_reason="По доступной стартовой ELO нет победы команды с вероятностью ниже 50%."),
        _award("best-game", "Лучший матч", "main",
               "Минимальная разница в счёте среди завершённых игр; ничьи считаются разницей 0.",
               best_game, ascending=True, unit="разница очков",
               unavailable_reason="Нет завершённых матчей."),
        _award("turnovers", "Подарки сопернику", "fun",
               "Больше всего потерь мяча командой: перехваты + фамблы нападения по игровым протоколам.",
               turnovers, unit="потерь", positive_only=True,
               unavailable_reason="В доступных протоколах потерь мяча не зафиксировано."),
        _award("sacks", "Охотник за QB", "fun",
               "Игрок защиты с наибольшим числом сэков в протоколе матча.",
               sacks, unit="сэков", positive_only=True,
               unavailable_reason="В протоколах недели не зафиксировано сэков защиты."),
        _award("leader-dependence", "Всё через лидера", "fun",
               "Самая высокая доля фэнтези-очков лучшего игрока команды среди положительных очков нападения этой команды.",
               dependence, unit="доля лидера · %",
               unavailable_reason="Для команд нет положительных очков нападения в игровых протоколах."),
        _award("defense-team", "Стена недели", "fun",
               "Среди команд с завершённым матчем — меньше всего пропущенных очков. При равенстве награду делят.",
               defense_teams, ascending=True, unit="очков пропущено",
               sample_size=len(defense_teams), unavailable_reason="Нет завершённых матчей для сравнения."),
        _award("sacks-allowed", "QB под прессом", "fun",
               "Команда, нападение которой получило больше всего сэков по игровым протоколам.",
               sacks_allowed, unit="сэков", positive_only=True,
               unavailable_reason="В протоколах недели не зафиксировано сэков на нападении."),
        _award("blowout", "Разгром недели", "fun",
               "Победа с самой большой разницей в счёте.",
               blowouts, unit="разница очков", unavailable_reason="Нет завершённых матчей с победителем."),
        _award("punts", "Парад пантов", "fun",
               "Команда с наибольшим числом пантов, отмеченных в игровых протоколах.",
               punts, unit="пантов", positive_only=True,
               unavailable_reason="В доступных протоколах панты не отмечены."),
    ]
    counts = {
        "completedGames": len(completed),
        "boxscoreGames": len(box_games),
        "missingBoxscoreGames": missing_box,
    }
    return rows, counts


def _find_game(games: list[dict[str, Any]], game_id: str) -> dict[str, Any]:
    for game in games:
        if _game_id(game) == game_id:
            return game
    raise ValueError(f"Missing scheduled game row {game_id}")


def _attach_portrait_refs(rows: list[dict[str, Any]], players: dict[str, dict[str, Any]]) -> None:
    """Bind player nominees to export portrait IDs and available local assets only."""
    asset_root = ASSET_DIR / "portraits"
    for award in rows:
        for group in (award.get("winners", []), award.get("contenders", [])):
            for candidate in group:
                player_id = candidate.get("playerId")
                if not player_id:
                    continue
                details = players.get(str(player_id), {})
                portrait_id = str(details.get("portraitId", "")).strip()
                local_asset = asset_root / f"{portrait_id}.png" if portrait_id else None
                if local_asset and local_asset.is_file():
                    candidate["portraitSrc"] = f"assets/portraits/{portrait_id}.png"
                    candidate["portraitStatus"] = f"Локальный портрет из выгрузки · portraitId {portrait_id}"
                elif str(details.get("custom_portrait_url", "")).strip():
                    candidate["portraitSrc"] = None
                    candidate["portraitStatus"] = (
                        "В выгрузке есть альтернативный портрет, но его соответствие не подтверждено; "
                        "показана эмблема команды."
                    )
                else:
                    candidate["portraitSrc"] = None
                    suffix = f" · portraitId {portrait_id}" if portrait_id else ""
                    candidate["portraitStatus"] = (
                        f"Локальный портрет{suffix} не найден; показана эмблема команды."
                    )


def _expectation_chart(games: list[dict[str, Any]], elo: dict[str, float]) -> list[dict[str, Any]]:
    """Compare each completed team's actual result with its pregame ELO expectation."""
    chart: list[dict[str, Any]] = []
    for game in games:
        if not _completed(game) or is_force_win(game):
            continue
        home, away = str(game.get("homeTeam", "")).strip(), str(game.get("awayTeam", "")).strip()
        probability = _elo_win_probability(home, away, elo)
        if probability is None:
            continue
        view = _game_view(game)
        home_score, away_score = view["homeScore"], view["awayScore"]
        home_actual = 0.5 if home_score == away_score else (1.0 if home_score > away_score else 0.0)
        away_actual = 1.0 - home_actual
        home_delta = (home_actual - probability) * 100.0
        away_delta = (away_actual - (1.0 - probability)) * 100.0
        chart.append({
            "gameId": _game_id(game),
            "label": f"{home} {view['score']} {away}",
            "score": view["score"],
            "home": {"team": home, "logoSlug": TEAM_LOGOS.get(home), "deltaPct": _rounded(home_delta)},
            "away": {"team": away, "logoSlug": TEAM_LOGOS.get(away), "deltaPct": _rounded(away_delta)},
            "surprisePct": _rounded(abs(home_delta)),
        })
    return sorted(chart, key=lambda item: (-abs(item["surprisePct"] or 0), item["gameId"]))


def build_report(inputs: dict[str, Any], *, week_index: int | None = None,
                 stage_index: int | None = None) -> dict[str, Any]:
    context = inputs["context"]
    default_stage = inputs.get("stageIndex", getattr(context, "export_stage_index", 1))
    selected_stage = int(default_stage if stage_index is None else stage_index)
    selected_week = int(context.export_week_index if week_index is None else week_index)
    if selected_week < 0:
        raise ValueError("weekIndex must be zero or greater")
    if selected_stage < 0:
        raise ValueError("stageIndex must be zero or greater")

    season_games = [
        game for game in inputs["games"]
        if str(game.get("seasonIndex", "")).strip() == str(context.csv_season_index)
        and str(game.get("stageIndex", "")).strip() == str(selected_stage)
        and not flag(game.get("is_superseded", False))
        and _integer(game, "weekIndex", -1) >= 0
    ]
    weeks = sorted({
        _integer(game, "weekIndex") for game in season_games
        if _completed(game) and not is_force_win(game)
    })
    if selected_week not in weeks:
        weeks.append(selected_week)
        weeks.sort()

    weekly_reports: list[dict[str, Any]] = []
    for current_week in weeks:
        scheduled = [game for game in season_games if _integer(game, "weekIndex", -1) == current_week]
        analytical_scheduled = [game for game in scheduled if not is_force_win(game)]
        rows, counts = _build_week_rows(
            scheduled, inputs["evidence"], inputs["players"], inputs["users"], inputs["elo"],
        )
        _attach_portrait_refs(rows, inputs["players"])
        completed_count = sum(_completed(game) for game in analytical_scheduled)
        week_summary = {
            "weekIndex": current_week,
            "label": _week_label(selected_stage, current_week),
            "scheduledGames": len(analytical_scheduled),
            "completedGames": int(completed_count),
            "boxscoreGames": counts["boxscoreGames"],
            "missingBoxscoreGames": counts["missingBoxscoreGames"],
            "forceWinsExcluded": len(scheduled) - len(analytical_scheduled),
            "preliminary": int(completed_count) < len(analytical_scheduled),
        }
        week_limitations = [
            "Игровые действия берутся только из проверенных протоколов матчей; сезонные суммы не используются для недельных наград.",
            f"Сенсация использует {inputs['eloColumn']} из текущего снимка. Более поздние предматчевые ELO по неделям недоступны.",
            "Вероятность для сенсации рассчитана экспериментальной логистической формулой Elo с масштабом 400 очков.",
            "MVP и индивидуальные награды используют исходные fantasy_points NeonSportz; составители рейтингов и веса не менялись.",
            "GM недели и шуточные награды — экспериментальные правила для совместного обсуждения.",
        ]
        if counts["missingBoxscoreGames"]:
            week_limitations.append(
                f"Для {counts['missingBoxscoreGames']} завершённых матчей выбранной недели протокол не найден; "
                "награды по счёту доступны, личные игровые показатели могут быть неполными."
            )
        if week_summary["preliminary"]:
            week_limitations.append("Неделя частичная: все награды показаны как предварительные.")
        weekly_reports.append({
            "weekIndex": current_week,
            "summary": week_summary,
            "limitations": week_limitations,
            "rows": rows,
            "expectationChart": _expectation_chart(scheduled, inputs["elo"]),
        })

    selected = next(week for week in weekly_reports if week["weekIndex"] == selected_week)

    sources = [
        {"path": "MEGA_games.csv", "use": "Сезон, неделя, соперники, итоговый счёт и замены записей."},
        {"path": "data/performance_evidence/manifest.json", "use": "Hash-checked протоколы с индивидуальной статистикой по game id."},
        {"path": "MEGA_players.csv", "use": "yearsPro и rosterId для определения новичков и portraitId для локального портретного сопоставления."},
        {"path": "mega/experiments/assets/teams/", "use": "32 локальные эмблемы для героев, матчей и графика."},
        {"path": "MEGA_users.csv", "use": "Связь команды с GM."},
        {"path": "mega_elo.csv", "use": f"Предматчевая оценка сенсации: {inputs['eloColumn']}."},
        {"path": "docs/data/import_metadata.json", "use": "Текущий сезон, стадия, неделя, snapshotId и проверка входных хешей."},
    ]
    return {
        "feature": "awards",
        "schemaVersion": 1,
        "snapshotId": context.snapshot_id,
        "seasonIndex": context.csv_season_index,
        "stageIndex": selected_stage,
        "weekIndex": selected_week,
        "teamLogos": TEAM_LOGOS,
        "period": selected["summary"],
        "sources": sources,
        "limitations": selected["limitations"],
        "rows": selected["rows"],
        "expectationChart": selected["expectationChart"],
        "availableWeeks": [
            {"weekIndex": week["weekIndex"], "label": week["summary"]["label"],
             "preliminary": week["summary"]["preliminary"]}
            for week in weekly_reports
        ],
        "weeks": weekly_reports,
    }

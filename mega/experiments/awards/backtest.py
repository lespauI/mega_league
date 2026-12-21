"""Newspaper MVP selection and offline comparison. Run python3 -m mega.experiments.awards.backtest."""
from collections import defaultdict
from math import log
from pathlib import Path
from . import report as data

GROUPS = {"QB": "QB", "HB": "HB FB", "WR": "WR TE", "DL": "DT LEDGE REDGE",
          "LB": "MIKE SAM WILL", "DB": "CB FS SS"}
POSITIONS = {pos: key for key, names in GROUPS.items() for pos in names.split()}


def metrics(group, stat):
    def n(key):
        return float(stat.get(key) or 0)
    if group == "QB":
        attempts = n("passAtt")
        return {"passYds": n("passYds"), "netTD": n("passTDs")+n("rushTDs")-n("passInts"),
                "YPA": n("passYds")/attempts if attempts >= 15 else 0, "rushYds": n("rushYds")}
    if group in ("WR", "HB"):
        return {"yards": n("rushYds")+n("recYds"), "TD": n("rushTDs")+n("recTDs"),
                "rec": n("recCatches"), "YPC": n("rushYds")/n("rushAtt") if n("rushAtt")>=10 else 0}
    return {key: n(key) for key in data.DEFENSE_FIELDS}


def context(player, elo):
    game = player["game"]
    home = player["team"] == game["homeTeam"]
    opponent = game["awayTeam" if home else "homeTeam"]
    margin = (game["homeScore"]-game["awayScore"]) * (1 if home else -1)
    strength = (sum(v < elo[opponent] for v in elo.values()) / (len(elo)-1)
                if opponent in elo and len(elo)>1 else .5)
    result = 1 if margin > 0 else .5 if margin == 0 else 0
    return (result + strength + max(0, 1-abs(margin)/24))/3


def impact(group, stat):
    """One unit per sack or takeaway, a return TD upgrades the turnover."""
    def n(key):
        return float(stat.get(key) or 0)
    if group in ("QB", "HB", "WR"):
        touchdowns = n("rushTDs")+n("recTDs")+n("passTDs")
        attempts = n("passAtt")+n("rushAtt")+n("recCatches")
        yards = n("passYds")+n("rushYds")+n("recYds")
        efficiency = min(1, yards/max(10, attempts)/10)
        return min(1, max(0, touchdowns+efficiency-n("passInts")-n("rushFum"))/5)
    turnovers = n("defInts")+max(n("defForcedFum"), n("defFumRec"))
    plays = max(turnovers,n("defTDs")) + .75*n("defTDs")+n("defSacks")+1.5*n("defSafeties")
    return min(1, plays/3.5)


def score_pool(pool, history):
    best = max((p["fp"] for p in pool), default=1)
    for p in pool:
        sample = history[p["group"]]
        rarity = 0
        for key, value in p["line"].items():
            if value <= 0 or len(sample)<2:
                continue
            count = sum(row[key]>=value for row in sample)
            tail = log(len(sample)/count)/log(len(sample))
            if key == "defTotalTackles":
                tail = min(.5, tail)
            rarity = max(rarity, tail)
        p["score"] = 45*p["fp"]/best + 25*rarity + 20*p["impact"] + 10*p["context"]


def compare(inputs):
    history = defaultdict(list)
    weeks = defaultdict(list)
    for game in inputs["games"]:
        if (int(game["seasonIndex"]) == inputs["context"].csv_season_index and int(game["stageIndex"]) == 1
                and data._completed(game) and not data.flag(game.get("is_superseded", False))
                and not data.is_force_win(game) and data._game_id(game) in inputs["evidence"]):
            weeks[int(game["weekIndex"])].append(game)
    for week, games in sorted(weeks.items()):
        pools = defaultdict(list)
        for p in data._verified_players(games, inputs["evidence"]):
            group = POSITIONS.get(p["position"])
            if not group:
                continue
            stat = p["stat"]
            side = "offense" if group in ("QB","HB","WR") else "defense"
            fields = data.OFFENSE_FIELDS if side == "offense" else data.DEFENSE_FIELDS
            if not any(float(stat.get(k) or 0) for k in fields):
                continue
            line = metrics(group, stat)
            history[group].append(line)
            fp = float(stat.get("fantasy_points") or 0)
            if fp > 0:
                pools[side].append(dict(name=p["name"], group=group, fp=fp, line=line,
                    id=p["id"], game=p["game"]["id"], impact=impact(group, stat), context=context(p, inputs["elo"]),
                    rookie=str(inputs["players"].get(p["id"],{}).get("yearsPro"))=="0"))
        for side, pool in pools.items():
            score_pool(pool, history)
            old = min(pool,key=lambda p:(-p["fp"],p["id"]))
            ranked = sorted(pool,key=lambda p:(-p["score"],-p["fp"],p["id"]))
            rookie = next((p for p in ranked[1:] if p["rookie"]),None)
            others = {}
            for p in ranked[1:]:
                if p != rookie:
                    others.setdefault(p["group"],p)
            yield week+1, side, old, ranked, rookie, list(others.values())


if __name__ == "__main__":
    for w, side, old, ranked, rookie, others in compare(data.load_inputs(Path.cwd())):
        print(w,side,old["name"],"→",[(p["name"],round(p["score"],2),p["fp"]) for p in ranked[:3]])
        print("Rookie:",rookie and rookie["name"],"Performers:",[p["name"] for p in others])

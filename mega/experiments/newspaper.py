"""Deterministic editorial picks. Earlier issues never use later results."""
from scripts.generate_index import categorize_files, load_games, load_teams_data, week18_state
import json


def active_pages(root, metadata):
    games = load_games(metadata["seasonIndex"], csv_path=root / "MEGA_games.csv")
    teams = load_teams_data(root / "MEGA_teams.csv")
    groups = categorize_files(final_week=week18_state(games, teams) != "unavailable")
    available = {name for files in groups.values() for name in files}
    pages = json.loads((root / "docs/site_manifest.json").read_text())["pages"]
    return [{k: p[k] for k in ("path", "title", "section", "description")}
            for p in pages if p["path"] in available]


def game_to_watch(rooting):
    candidates = []
    for game in rooting["games"]:
        changes = []
        for team in (game["home"], game["away"]):
            a, b = [game["outcomes"][k]["teams"][team] for k in ("H", "A")]
            if not (a["reliable"] and b["reliable"]):
                break
            changes.append(abs(a["playoffProbability"] - b["playoffProbability"]))
        if len(changes) == 2:
            candidates.append({"id": game["id"], "sum": sum(changes), "changes": changes})
    return max(candidates, key=lambda x: x["sum"], default=None)


def front_page(rows, week, previous_kind=None):
    games = [row for row in rows if row["weekIndex"] <= week and not row["forceWin"]
             and row["teamScore"] is not None and row["opponentScore"] is not None]
    now = sorted((r for r in games if r["weekIndex"] == week),
                 key=lambda r: (-r["teamScore"], r["team"]))
    if not now:
        return None
    prior = [r["teamScore"] for r in games if r["weekIndex"] < week]
    best = now[0]
    loser = next((r for r in now if r["teamScore"] < r["opponentScore"]), None)
    biggest = max(now, key=lambda r: r["teamScore"] - r["opponentScore"])
    choices = []
    if prior and best["teamScore"] > max(prior):
        choices.append(("record", best))
    shutout = next((r for r in now if r["opponentScore"]==0 and r["teamScore"]>0), None)
    if shutout and not prior:
        choices.append(("shutout", shutout))
    if biggest["teamScore"] - biggest["opponentScore"] >= 40:
        choices.append(("margin", biggest))
    if loser and loser["allPlayWinPct"] is not None and loser["allPlayWinPct"] >= .75:
        choices.append(("unlucky", loser))
    if shutout:
        choices.append(("shutout", shutout))
    narrow = [r for r in now if 0 < r["teamScore"]-r["opponentScore"] <= 3]
    if len(narrow)>=3:
        choices.append(("close", min(narrow, key=lambda r:r["teamScore"]-r["opponentScore"])))
    choices.append(("total", max(now, key=lambda r:r["teamScore"]+r["opponentScore"])))
    if narrow:
        choices.append(("edge", narrow[0]))
    kind,lead = next((c for c in choices if c[0]!=previous_kind), choices[0])
    return {"kind": kind, "team": lead["team"], "opponent": lead["opponent"],
            "narrow": len(narrow), "points": lead["teamScore"], "against": lead["opponentScore"],
            "wins": lead["allPlayW"], "sample": lead["allPlaySampleSize"],
            "previous": max(prior, default=None),
            "scores": [[r["team"], r["teamScore"]] for r in now]}

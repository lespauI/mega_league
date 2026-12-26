"""Shared NeonSportz game phase and Force Win rules."""


COMPLETED_STATUSES = frozenset({"2", "3", "4"})
REGULAR_SEASON_WEEKS = 18
REGULAR_SEASON_GAMES_PER_TEAM = 17


def is_regular_season_week(week_index):
    return 0 <= week_index < REGULAR_SEASON_WEEKS


def is_regular_season_game(row):
    # NeonSportz uses stage 1 for both the regular season and the playoffs.
    return str(row.get("stageIndex", "")).strip() == "1" and is_regular_season_week(
        int(row.get("weekIndex") or 0)
    )


def flag(value):
    value = str(value).strip().lower()
    if value not in {"true", "false", "1", "0"}:
        raise ValueError(f"Invalid game flag: {value!r}")
    return value in {"true", "1"}


def is_current_game(row):
    """Keep the replacement row when NeonSportz supersedes a game."""
    return not flag(row.get("is_superseded", "False"))


def is_active_regular_season_game(row, season_index):
    return (
        str(row.get("seasonIndex", "")).strip() == str(season_index)
        and is_regular_season_game(row)
        and is_current_game(row)
    )


def is_force_win(game):
    return any([flag(game["home_fw"]), flag(game["away_fw"])])


# Commissioner-confirmed results missing flags in the NeonSportz export.
# Match the CSV id (not gameId), never a recurring matchup alone.
def apply_force_win_corrections(rows):
    confirmed = {
        "45554606": ("2", "Titans", "Dolphins", "away_fw"),
        "45554641": ("4", "Titans", "Colts", "away_fw"),
        "45554642": ("4", "Steelers", "Ravens", "home_fw"),
    }
    changed = {}
    for row in rows:
        key = row["id"]
        if key not in confirmed or flag(row["is_superseded"]) or row["status"] not in COMPLETED_STATUSES:
            continue
        week, home, away, winner = confirmed[key]
        if (row["seasonIndex"], row["stageIndex"], row["weekIndex"], row["homeTeam"], row["awayTeam"]) != ("1", "1", week, home, away):
            raise ValueError(f"Unexpected game for Force Win correction {key}")
        margin = int(row["homeScore"]) - int(row["awayScore"])
        loser = "away_fw" if winner == "home_fw" else "home_fw"
        if flag(row[loser]) or margin == 0 or (margin > 0) != (winner == "home_fw"):
            raise ValueError(f"Conflicting Force Win result for {key}")
        if not flag(row[winner]):
            row[winner] = "True"
            changed[key] = winner
    return changed

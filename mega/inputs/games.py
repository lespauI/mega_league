"""Shared NeonSportz game phase and Force Win rules."""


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

"""Recover the Madden 27 baseline from Git and the final regular-season ZIP."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from mega.roster.history import observation, write_history
from mega.roster.inputs import build_team_index, normalize_player_row, read_csv, read_teams
from mega.roster.scoring import build_team_metrics

# Last available export of each week. The Nov 10 commit only had six Week 18 games.
REVISIONS = ("03fdd06", "1c3842c", "15360fa", "60148a9", "39a5823", "f399f30",
             "archive", "d3ffb74", "22196f2", "fc37984")
FILES = ("MEGA_players.csv", "MEGA_teams.csv", "MEGA_games.csv")


def recover(revision, folder):
    if revision == "archive":
        source = ROOT / "archive/madden-27/season-1-regular-season"
        meta = json.loads((source / "import_metadata.json").read_text())
        archive = source / "MEGA_neonsportz_basic.zip"
        if hashlib.sha256(archive.read_bytes()).hexdigest() != meta["sourceArchives"]["basicInfoZipSha256"]:
            raise ValueError("Archive hash mismatch")
        with zipfile.ZipFile(archive) as bundle:
            for name in FILES:
                (folder / name).write_bytes(bundle.read(name))
    else:
        def show(name):
            return subprocess.check_output(["git", "show", f"{revision}:{name}"], cwd=ROOT)
        meta = json.loads(show("docs/data/import_metadata.json"))
        meta.setdefault("snapshotId", revision)
        for name in FILES:
            (folder / name).write_bytes(show(name))
    index = build_team_index(read_teams(folder / "MEGA_teams.csv"))
    players = [normalize_player_row(r, index) for r in read_csv(folder / "MEGA_players.csv")]
    squads = defaultdict(list)
    for player in players:
        if player["team_abbrev"] != "FA":
            squads[player["team_abbrev"]].append(player)
    return observation(meta, read_csv(folder / "MEGA_games.csv"), squads, build_team_metrics(players, index))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="New baseline file (never overwrites existing history)")
    args = parser.parse_args()
    if args.destination.exists():
        parser.error("Choose a new file to preserve later observations")
    with tempfile.TemporaryDirectory() as temp:
        write_history(args.destination, [recover(rev, Path(temp)) for rev in REVISIONS])

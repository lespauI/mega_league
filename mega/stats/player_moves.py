"""NeonSportz transaction history and regular-season box scores by roster ID."""
import csv
import json
import tarfile
from collections import defaultdict

from mega.inputs.performance_api import API, APIClient


def refresh_transactions(root, full=False):
    """Reuse older pages only after reaching a known event and checking the count."""
    path = root / 'data/transactions.json'
    old = [] if full or not path.exists() else json.loads(path.read_text())
    client = APIClient()
    rows = []
    url = API + 'transactions/'
    while url:
        page = client.get(url)
        for event in page['results']:
            if old and event['id'] == old[0][0]:
                rows.extend(old)
                break
            player = event['player']
            rows.append([event['id'], event['created'], event['action'], event['old_team'],
                         event['team']['displayName'], player['rosterId'], player['fullName']])
        else:
            url = page['next']
            continue
        break
    if len(rows) != page['count'] or len({r[0] for r in rows}) != len(rows):
        raise ValueError('Transactions changed during import; retry with --full-refresh')
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(rows, ensure_ascii=False))
    temp.replace(path)


def movements(rows, teams):
    previous = {}
    for _, stamp, action, old, club, pid, name in sorted(rows, key=lambda r: (r[1], r[0])):
        pid = str(pid)
        if action == 2:  # release
            previous[pid] = club
        elif action in (1, 3):
            source = teams[str(old)] if action == 3 else previous.get(pid)
            date = stamp[:10]
            period = 's1' if date < '2026-11-29' else 'off' if date < '2026-12-09' else 's2'
            yield dict(id=pid, name=name, date=date, period=period, origin=source, team=club,
                       kind='trade' if action == 3 else 'fa')
            previous[pid] = club


def lines(bundle, game_ids):
    result = defaultdict(lambda: defaultdict(int))
    with tarfile.open(fileobj=bundle, mode='r:gz') as archive:
        for gid in game_ids:
            game = json.load(archive.extractfile(f'games/{gid}.json'))
            for side in game['sides'].values():
                for p in side['players'].values():
                    row = result[p['playerId'], side['team']]
                    row['games'] += 1
                    for k in ('passYds','rushYds','recYds','passTDs','rushTDs','recTDs',
                              'defInts','defSacks','defTotalTackles','fGMade','puntAtt'):
                        if p.get(k):
                            row[k] += float(p[k])
    return [[pid, club, dict(values)] for (pid,club),values in sorted(result.items())]


def build_report(root):
    def read(name):
        with (root/name).open(encoding='utf-8-sig') as file:
            return list(csv.DictReader(file))
    meta = json.loads((root/'docs/data/import_metadata.json').read_text())
    if (meta['game'], meta['seasonIndex']) != ('Madden 27', 1):
        raise ValueError('Player moves need updated season boundaries for this cycle')
    teams = {r['id']:r['displayName'] for r in read('MEGA_teams.csv')}
    players = {r['rosterId']:r['position'] for r in read('MEGA_players.csv')}
    events = list(movements(json.loads((root/'data/transactions.json').read_text()), teams))
    ids = {e['id'] for e in events}
    stats = defaultdict(list)
    first = json.loads((root/'data/madden27-s1-lines.json').read_text())
    with (root/'data/performance_evidence/snapshot.tar.gz').open('rb') as bundle:
        second = lines(bundle, [r['id'] for r in read('output/performance/games.csv')
                                if r['status'] in ('2','3') and int(r['weekIndex']) < 18])
    for season, rows in enumerate((first, second), 1):
        for pid, team, values in rows:
            if pid in ids:
                stats[pid].append(dict(season=season,team=team,**values))
    data = dict(events=events, stats=stats, positions={pid:players.get(pid,'') for pid in sorted(ids)},
                codes={r['displayName']:r['abbrName'] for r in read('MEGA_teams.csv')})
    (root/'output/player_moves.json').write_text(json.dumps(data, ensure_ascii=False, sort_keys=True))

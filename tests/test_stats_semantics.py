import tempfile
import csv
import unittest
from pathlib import Path
from unittest.mock import patch

from mega.stats import rankings, team, usage


class StatsSemanticsTests(unittest.TestCase):
    def write_csv(self, directory, name, rows):
        path = Path(directory) / name
        keys = list(dict.fromkeys(key for row in rows for key in row)) or ['unused']
        with path.open('w', newline='', encoding='utf-8') as stream:
            writer = csv.DictWriter(stream, fieldnames=keys)
            writer.writeheader()
            writer.writerows(rows)

    def test_safe_int_reads_decimal_integer_and_rejects_fraction(self):
        self.assertEqual(rankings.safe_int('1168.0'), 1168)
        self.assertEqual(rankings.safe_int('0'), 0)
        self.assertEqual(rankings.safe_int(''), 0)
        self.assertEqual(rankings.safe_int('3.5'), 0)

    def test_required_int_rejects_invalid_values_with_team_and_field(self):
        for value in ('', 'bad', '3.5', 'Infinity'):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "Browns.*offTotalYds"):
                rankings.required_int(value, team='Browns', field='offTotalYds')
        self.assertEqual(rankings.required_int('1168.0', team='Browns', field='offTotalYds'), 1168)

    def test_active_rankings_rejects_bad_required_team_fields(self):
        fields = ('offPassYds','offRushYds','offTotalYds','defPassYds','defRushYds','defTotalYds','tODiff')
        for field in fields:
            with self.subTest(field=field), tempfile.TemporaryDirectory() as d:
                base = Path(d)
                team_row = {'displayName':'Browns','seasonIndex':'1','totalWins':'1','totalLosses':'0','totalTies':'0'}
                team_row.update({name:'0' for name in fields})
                team_row[field] = 'bad'
                self.write_csv(base, 'MEGA_teams.csv', [team_row])
                self.write_csv(base, 'MEGA_rankings.csv', [{'team':'Browns','seasonIndex':'1','stageIndex':'1','weekIndex':'0','rank':'1'}])
                (base / 'output').mkdir()
                with (base / 'output' / 'team_aggregated_stats.csv').open('w', newline='', encoding='utf-8') as stream:
                    csv.writer(stream).writerow(['team','wins','losses','ties'])
                with patch.object(rankings, 'performance_enabled', return_value=True), patch.object(rankings, 'read_elo_map', return_value={}):
                    with self.assertRaisesRegex(ValueError, f"Browns.*{field}"):
                        rankings.aggregate_rankings_stats(base)

    def test_rankings_transfers_all_yardage_and_turnover_values_and_rates(self):
        team_row = {'displayName': 'Browns', 'totalWins': '2', 'totalLosses': '1', 'totalTies': '0',
                    'offPassYds':'800.0', 'offRushYds':'368.0', 'offTotalYds':'1168.0',
                    'defPassYds':'500.0', 'defRushYds':'212.0', 'defTotalYds':'712.0',
                    'ptsFor':'60', 'ptsAgainst':'30', 'netPts':'30', 'tODiff':'10'}
        rank_row = {'team': 'Browns', 'seasonIndex': '1', 'weekIndex': '3'}
        stats = {'team': 'Browns', 'offPassYds': '800.0', 'offRushYds': '368.0', 'offTotalYds': '1168.0',
                 'defPassYds': '500.0', 'defRushYds': '212.0', 'defTotalYds': '712.0',
                 'ptsFor': '60', 'ptsAgainst': '30', 'netPts': '30', 'tODiff': '10'}
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            def fake_load(path):
                path = Path(path)
                if path.name == 'MEGA_rankings.csv': return [rank_row]
                if path.name == 'MEGA_teams.csv': return [team_row]
                if path.name == 'team_aggregated_stats.csv': return [stats]
                return []
            with patch.object(rankings, 'load_csv', side_effect=fake_load):
                result = rankings.aggregate_rankings_stats(base)[0]
        for field, value in {'offPassYds':800, 'offRushYds':368, 'offTotalYds':1168,
                             'defPassYds':500, 'defRushYds':212, 'defTotalYds':712, 'tODiff':10}.items():
            self.assertEqual(result[field], value, field)
        self.assertAlmostEqual(result['offTotalYdsPg'], 1168 / 3)
        self.assertAlmostEqual(result['defTotalYdsPg'], 712 / 3)

    def test_published_rankings_reject_silent_zeroes_and_wrong_denominators(self):
        with tempfile.TemporaryDirectory() as d:
            output = Path(d)
            (output / 'performance').mkdir()
            totals = {field: '12.0' for field in rankings.TEAM_TOTALS}
            self.write_csv(output, 'performance/teams.csv', [
                dict(totals, displayName='Browns', performanceGames=3)])
            row = dict(totals, team='Browns', games=3, rank=1,
                       offTotalYdsPg=4, defTotalYdsPg=4, tODiffPerGame=4)
            self.write_csv(output, 'team_rankings_stats.csv', [row])
            rankings.validate_rankings(output)
            for field in (*rankings.TEAM_TOTALS, *rankings.TEAM_RATES, 'games'):
                with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'Browns'):
                    self.write_csv(output, 'team_rankings_stats.csv', [{**row, field: 0}])
                    rankings.validate_rankings(output)

    def test_missing_games_has_no_per_game_rate(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            rows = {
                'MEGA_rankings.csv': [{'team':'Browns','seasonIndex':'1','stageIndex':'1','weekIndex':'0','rank':'1'}],
                'MEGA_teams.csv': [{'displayName':'Browns','seasonIndex':'1','totalWins':'0','totalLosses':'0','totalTies':'0', 'offTotalYds':'100.0'}],
                'team_aggregated_stats.csv': [],
            }
            with patch.object(rankings, 'load_csv', side_effect=lambda path: rows.get(Path(path).name, [])):
                result = rankings.aggregate_rankings_stats(base)[0]
        self.assertIsNone(result['offTotalYdsPg'])
        self.assertIsNone(result['tODiffPerGame'])

    def test_usage_exports_denominators(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            def fake_load(path):
                name = Path(path).name
                if name == 'MEGA_teams.csv': return [{'displayName':'Browns','seasonIndex':'1','totalWins':'1','totalLosses':'0','totalTies':'0'}]
                if name == 'player_team_stints.csv': return [{'team':'Browns','recTotalCatches':'16','rushTotalAtt':'12','player__fullName':'A','player__position':'TE'}]
                return []
            with patch.object(usage, 'load_csv', side_effect=fake_load):
                row = usage.aggregate_player_usage(base)[0]
        self.assertEqual(row['team_games'], 1)
        self.assertEqual(row['total_catches'], 16)
        self.assertEqual(row['rushing_attempts'], 12)

    def test_fg_percentages_are_blank_when_no_attempts(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            for name in ('MEGA_passing.csv','MEGA_rushing.csv','MEGA_receiving.csv','MEGA_defense.csv','MEGA_punting.csv'):
                self.write_csv(base, name, [])
            self.write_csv(base, 'MEGA_teams.csv', [
                {'displayName':'Browns','seasonIndex':'1','totalWins':'1','totalLosses':'0','totalTies':'0'},
                {'displayName':'Bills','seasonIndex':'1','totalWins':'1','totalLosses':'0','totalTies':'0'},
            ])
            for name, headers in {
                'MEGA_passing.csv': ['player__rosterId','team__displayName','gamesPlayed','passTotalYds'],
                'MEGA_rushing.csv': ['player__rosterId','team__displayName','gamesPlayed','rushTotalYds'],
                'MEGA_receiving.csv': ['player__rosterId','team__displayName','gamesPlayed','recTotalYds'],
                'MEGA_defense.csv': ['player__rosterId','team__displayName','gamesPlayed','defTotalTackles'],
                'MEGA_punting.csv': ['player__rosterId','team__displayName','gamesPlayed'],
            }.items():
                with (base / name).open('w', newline='', encoding='utf-8') as stream:
                    csv.writer(stream).writerow(headers)
            self.write_csv(base, 'MEGA_kicking.csv', [
                {'player__rosterId':'1','gamesPlayed':'1','team__displayName':'Bills','fGTotalAtt':'1','fGTotalMade':'0','fGTotal50PlusAtt':'1','fGTotal50PlusMade':'0'},
            ])
            (base / 'output').mkdir()
            with (base / 'output' / 'player_team_stints.csv').open('w', newline='', encoding='utf-8') as stream:
                csv.writer(stream).writerow(['seasonIndex','team','player__rosterId','multi_team_season'])
            rows = {r['team']: r for r in team.aggregate_team_stats(base)}
        self.assertIsNone(rows['Browns']['fg_pct'])
        self.assertIsNone(rows['Browns']['fg_50plus_pct'])
        self.assertEqual(rows['Bills']['fg_pct'], 0)
        self.assertEqual(rows['Bills']['fg_50plus_pct'], 0)


if __name__ == '__main__':
    unittest.main()

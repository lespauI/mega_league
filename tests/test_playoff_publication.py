import csv
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from scripts.calc_playoff_probabilities import (
    calculate_team_stats,
    check_mathematical_certainty,
    determine_playoff_teams,
    load_data,
)
from scripts.calc_sos_by_rankings import read_games_split, read_teams_info
from scripts.calc_sos_elo import read_games
from scripts.playoff_race_table import create_html_table, format_probability
from scripts.top_pick_race_analysis import create_markdown_report, get_draft_race, read_standings
from scripts.week18_simulator import create_simulator_html, load_games, week18_state


def write_rows(path, rows):
    with path.open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


class ActiveGameReadersTests(unittest.TestCase):
    def test_schedule_standings_performance_and_draft_agree_on_game_eligibility(self):
        fixture = {
            'id': '0', 'gameId': '0', 'homeTeam': 'Alpha', 'awayTeam': 'Beta',
            'homeScore': '14', 'awayScore': '14', 'seasonIndex': '1', 'stageIndex': '1',
            'weekIndex': '0', 'status': '2', 'home_fw': 'False', 'away_fw': 'False', 'is_superseded': 'False',
        }
        variations = (
            {'id': 'tie'},
            {'id': 'superseded', 'weekIndex': '1', 'homeScore': '21', 'is_superseded': 'True'},
            {'id': 'force', 'weekIndex': '1', 'homeScore': '21', 'status': '3', 'home_fw': 'True'},
            {'id': 'pending', 'weekIndex': '17', 'status': '1'},
            {'id': 'wild-card', 'weekIndex': '18', 'awayScore': '28'},
            {'id': 'preseason', 'stageIndex': '0', 'awayScore': '28'},
            {'id': 'other-season', 'seasonIndex': '0', 'awayScore': '28'},
        )
        teams = [
            {'displayName': name, 'conferenceName': 'AFC', 'divisionName': 'AFC East'}
            for name in ('Alpha', 'Beta')
        ]
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            games_path = root / 'MEGA_games.csv'
            teams_path = root / 'MEGA_teams.csv'
            write_rows(games_path, [{**fixture, **change, 'gameId': str(i)} for i, change in enumerate(variations)])
            write_rows(teams_path, teams)
            (root / 'output').mkdir()
            sos_rows = [
                {'team': name, 'conference': 'AFC', 'W': stats['W'], 'L': stats['L'], 'T': stats['T'],
                 'ranked_sos_avg': 0.4, 'past_ranked_sos_avg': 0.5, 'total_ranked_sos': 0.45, 'remaining_games': 1}
                for name, stats in read_teams_info(teams_path, games_path, 1).items()
            ]
            write_rows(root / 'output/ranked_sos_by_conference.csv', sos_rows)

            self.assertEqual(read_games_split(games_path, 1), ([('Alpha', 'Beta')], [('Alpha', 'Beta')]))
            self.assertEqual(read_games_split(games_path, 1, include_force_wins=True),
                             ([('Alpha', 'Beta')], [('Alpha', 'Beta'), ('Alpha', 'Beta')]))
            self.assertEqual([row['id'] for row in read_games(games_path, 0, 2)], ['tie', 'pending'])
            self.assertEqual([row['id'] for row in load_games(1, csv_path=games_path)], ['tie', 'force', 'pending'])

            original = Path.cwd()
            try:
                os.chdir(root)
                with patch('scripts.calc_playoff_probabilities.load_elo_data', return_value={}):
                    team_info, games, _ = load_data(season_index=1)
                draft_teams = get_draft_race(*read_standings())
            finally:
                os.chdir(original)

        official = calculate_team_stats(team_info, games)
        self.assertEqual((official['Alpha']['W'], official['Alpha']['L'], official['Alpha']['T']), (1, 0, 1))
        performance = team_info['Alpha']['performance_stats']
        self.assertEqual((performance['W'], performance['L'], performance['T']), (0, 0, 1))
        self.assertEqual([(t['team'], t['win_pct'], t['T']) for t in draft_teams],
                         [('Beta', 0, 1), ('Alpha', 1, 1)])
        draft_report = create_markdown_report(draft_teams)
        self.assertIn('Estimated draft order', draft_report)
        self.assertIn('Alpha (AFC) | 1-0-1', draft_report)


class PlayoffProbabilityDisplayTests(unittest.TestCase):
    def test_certainty_heuristic_misses_a_valid_elimination_scenario(self):
        teams = {team: {'conference': 'AFC', 'division': i // 2} for i, team in enumerate('ABCDEFGH')}
        completed = [
            {'home': home, 'away': away, 'home_score': 14, 'away_score': 7 if home_wins else 21,
             'completed': True}
            for (home, away), home_wins in [
                ('DC', True), ('GF', False), ('EA', True), ('BH', True),
                ('ED', False), ('BH', True), ('AF', True), ('CG', True),
            ]
        ]
        remaining = [{'home': home, 'away': away, 'completed': False} for home, away in ('EF', 'AC', 'GD', 'HB')]
        stats = calculate_team_stats(teams, completed + remaining)
        self.assertEqual(check_mathematical_certainty('A', teams, stats, completed + remaining), 'clinched')

        outcomes = [
            {'home': game['home'], 'away': game['away'], 'winner': winner,
             'loser': game['away'] if winner == game['home'] else game['home']}
            for game, winner in zip(remaining, 'FCGH')
        ]
        qualifiers, _, _ = determine_playoff_teams(teams, stats, outcomes)
        self.assertNotIn('A', qualifiers['AFC'])

    def test_estimates_at_both_ends_never_create_status_markers(self):
        estimates = {'A': 95.3, 'B': 94.9, 'C': 4.9, 'D': 5.1, 'E': 0.02, 'F': 99.98}
        teams = [
            {'team': team, 'W': 1, 'L': 0, 'T': 0, 'remaining_sos': 0.5, 'remaining_opponents': []}
            for team in estimates
        ]
        probabilities = {
            team: {
                'playoff_probability': round(value, 1),
                'simulation_probabilities': {'playoff_probability': value},
                'clinched': True,
                'eliminated': True,
            }
            for team, value in estimates.items()
        }
        html = create_html_table({'East': teams}, {}, probabilities, estimates, week=4)
        self.assertNotIn('Clinched', html)
        self.assertNotIn('Eliminated', html)
        self.assertNotIn('team-status', html)
        self.assertIn('<span class="prob-wrapper">&lt;1%', html)
        self.assertIn('<span class="prob-wrapper">&gt;99%', html)
        self.assertIn('data-team="A"', html)
        self.assertIn('team_scenarios.html?team=A', html)
        self.assertEqual(format_probability(0), '0%')
        self.assertEqual(format_probability(100), '100%')


class Week18AvailabilityTests(unittest.TestCase):
    def setUp(self):
        self.teams = {
            team: {'conference': conference, 'division': f'{conference} East', 'logo_url': ''}
            for team, conference in [('A', 'AFC'), ('B', 'AFC'), ('C', 'NFC'), ('D', 'NFC')]
        }
        self.games = [
            {'id': f'{home}-{week}', 'home': home, 'away': away, 'home_score': 17,
             'away_score': 17 if week == 0 else 10, 'week': week, 'completed': True}
            for week in [*range(16), 17] for home, away in [('A', 'B'), ('C', 'D')]
        ]

    def test_incomplete_earlier_game_or_schedule_blocks_direct_access(self):
        for invalid_games in (
            [dict(self.games[0], completed=False), *self.games[1:]],
            self.games[:-1],
            [dict(self.games[0], week=1), *self.games[1:]],
        ):
            with self.subTest(games=len(invalid_games)):
                self.assertEqual(week18_state(invalid_games, self.teams), 'unavailable')
                html = create_simulator_html(self.teams, invalid_games)
                self.assertIn('href="team_scenarios.html"', html)
                self.assertNotIn('Рассчитать seeds плей-офф', html)

    @unittest.skipUnless(shutil.which('node'), 'Node is required to exercise the generated simulator')
    def test_week18_locks_final_scores_and_counts_every_game_once(self):
        for complete in (False, True):
            with self.subTest(complete=complete):
                games = [*self.games[:-1], dict(self.games[-1], completed=complete)]
                self.assertEqual(week18_state(games, self.teams), 'complete' if complete else 'open')
                html = create_simulator_html(self.teams, games)
                self.assertEqual('Итоговые seeds плей-офф' in html, complete)
                javascript = html.split('<script>', 1)[1].split('initializeGames();', 1)[0]
                check_records = '''
for (const game of week18Games) gameSelections[game.id] = game.away;
const stats = calculateFinalStats();
console.log(JSON.stringify({
    pending: week18Games.map(game => game.id),
    records: Object.fromEntries(Object.entries(stats)
        .map(([team, {W, L, T, game_results}]) => [team, [W, L, T, game_results.length]]))
}));
'''
                result = json.loads(subprocess.run(
                    ['node'], input=javascript + check_records, capture_output=True,
                    text=True, check=True,
                ).stdout)
                self.assertEqual(result['pending'], [] if complete else ['C-17'])
                self.assertEqual(result['records'], {
                    'A': [16, 0, 1, 17], 'B': [0, 16, 1, 17],
                    'C': [16, 0, 1, 17] if complete else [15, 1, 1, 17],
                    'D': [0, 16, 1, 17] if complete else [1, 15, 1, 17],
                })

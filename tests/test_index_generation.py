"""An empty or partially imported cycle must not publish misleading results."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import generate_index
from scripts.cycle_context import canonical_input_sha256


class EmptyCycleIndexTests(unittest.TestCase):
    def test_briefing_counts_current_week_and_skips_byes_for_each_team(self):
        games = [
            dict(week=5, home='A', away='B', completed=False),
            dict(week=3, home='B', away='C', completed=False),
            dict(week=3, home='A', away='D', completed=True),
        ]
        teams = list('ABCD')
        schedule = generate_index.team_schedule(games, teams)
        self.assertEqual(schedule['A'], dict(week=6, opponent='B', home=True))
        self.assertEqual(schedule['B'], dict(week=4, opponent='C', home=True))
        self.assertEqual(schedule['C'], dict(week=4, opponent='B', home=False))
        self.assertIsNone(schedule['D'])
        page = generate_index.briefing(dict(seasonNumber=2, exportWeekIndex=3,
            exportStageIndex=1, completedThroughWeek=4, game='Madden 27'), games, teams)
        self.assertIn('Неделя 4', page)
        self.assertIn('Сыграно матчей: 1 из 2', page)

    def test_missing_exports_do_not_run_aggregation_or_link_dashboards(self):
        for present_inputs in ((), ('MEGA_teams.csv', 'MEGA_games.csv')):
            with self.subTest(present_inputs=present_inputs), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                docs = root / 'docs'
                docs.mkdir()
                (docs / 'team_stats_explorer.html').write_text('reusable dashboard')
                for name in present_inputs:
                    (root / name).write_text('header\n')
                with patch.object(generate_index, 'ROOT_DIR', root), \
                     patch.object(generate_index, 'DOCS_DIR', docs), \
                     patch.object(generate_index, 'SITE_MANIFEST_PATH', docs / 'site_manifest.json'), \
                     patch.object(generate_index, 'BUILD_MANIFEST_PATH', root / 'output' / 'build_manifest.json'), \
                     contextlib.redirect_stdout(io.StringIO()):
                    generate_index.main()
                page = (root / 'index.html').read_text()
                self.assertIn('Madden 27 — ожидаем данные лиги', page)
                self.assertIn('archive/madden-26/README.md', page)
                self.assertNotIn('href="docs/team_stats_explorer.html"', page)
                self.assertFalse((root / 'output').exists())

    def test_declared_page_inventory_requires_artifact_from_active_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            docs = root / 'docs'
            data = docs / 'data'
            output = root / 'output'
            data.mkdir(parents=True)
            output.mkdir()
            (docs / 'source.html').write_text('source')
            (docs / 'report.html').write_text('generated')
            (docs / 'playoff_dashboard.html').write_text('disabled feature')
            (data / 'data_manifest.json').write_text('{}')
            artifact = output / 'ready.csv'
            artifact.write_text('value\n1\n')
            digest = hashlib.sha256(artifact.read_bytes()).hexdigest()
            (root / 'MEGA_teams.csv').write_text('displayName\nAlpha\n')
            (root / 'mega_elo.csv').write_text('Team,Week 8+\nAlpha,1000\n')
            metadata = {
                'game': 'Madden 27', 'seasonIndex': 0, 'seasonNumber': 1,
                'calendarYear': 2026, 'completedThroughWeek': 12,
                'exportWeekIndex': 12, 'nextScheduledWeek': 13,
                'eloSourceWeek': 8, 'snapshotId': 'fixture-snapshot',
                'hashContractVersion': 3, 'hashNormalization': 'newline-lf-v1',
                'inputs': [
                    {'path': 'MEGA_teams.csv', 'canonicalSha256': canonical_input_sha256((root / 'MEGA_teams.csv').read_bytes())},
                    {'path': 'mega_elo.csv', 'canonicalSha256': canonical_input_sha256((root / 'mega_elo.csv').read_bytes())},
                ], 'enabledFeatures': [],
            }
            (data / 'import_metadata.json').write_text(json.dumps(metadata))
            (docs / 'site_manifest.json').write_text(json.dumps({
                'pages': [
                    {'path': 'source.html', 'kind': 'source'},
                    {'path': 'report.html', 'kind': 'generated', 'requires': ['output/ready.csv'], 'requiresData': ['team_stats']},
                    {'path': 'playoff_dashboard.html', 'kind': 'source', 'feature': 'community_predictions',
                     'requires': ['docs/data/playoff_dashboard.json'], 'requiresData': ['playoffs']},
                ],
            }))
            (output / 'build_manifest.json').write_text(json.dumps({
                'snapshotId': 'fixture-snapshot', 'artifacts': {'output/ready.csv': digest},
            }))

            with patch.object(generate_index, 'ROOT_DIR', root), \
                 patch.object(generate_index, 'DOCS_DIR', docs), \
                 patch.object(generate_index, 'SITE_MANIFEST_PATH', docs / 'site_manifest.json'), \
                 patch.object(generate_index, 'BUILD_MANIFEST_PATH', output / 'build_manifest.json'), \
                 patch.object(generate_index, 'validate_browser_data', return_value={'data': {'team_stats': '../../output/team_aggregated_stats.csv'}}):
                self.assertEqual(generate_index.categorize_files()['Reports & Visualizations'], ['report.html', 'source.html'])

                artifact.write_text('tampered\n')
                self.assertEqual(generate_index.categorize_files()['Reports & Visualizations'], ['source.html'])

    def test_rendering_navigation_does_not_run_aggregators(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            docs = root / 'docs'
            docs.mkdir()
            for name in ('MEGA_teams.csv', 'MEGA_games.csv', 'MEGA_players.csv'):
                (root / name).write_text('header\n')
            page = docs / 'stats_dashboard.html'
            page.write_text('dashboard')

            with patch.object(generate_index, 'ROOT_DIR', root), \
                 patch.object(generate_index, 'DOCS_DIR', docs), \
                 patch.object(generate_index, 'SITE_MANIFEST_PATH', docs / 'site_manifest.json'), \
                 patch.object(generate_index, 'BUILD_MANIFEST_PATH', root / 'output' / 'build_manifest.json'), \
                 patch('subprocess.run', side_effect=AssertionError('index rendering must not run subprocesses')), \
                 contextlib.redirect_stdout(io.StringIO()):
                generate_index.main()

            self.assertTrue((root / 'index.html').is_file())
            self.assertFalse((root / 'output').exists())


if __name__ == '__main__':
    unittest.main()

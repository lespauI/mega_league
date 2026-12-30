import unittest

from mega.stats.player_moves import movements


class PlayerMovesTest(unittest.TestCase):
    def test_return_and_signings(self):
        events = [
            [5, '2026-12-19', 3, 5, 'Chiefs', 123, 'A'],
            [4, '2026-12-08', 1, None, 'Raiders', 123, 'A'],
            [3, '2026-11-30', 2, None, 'Chiefs', 123, 'A'],
            [2, '2026-11-02', 1, None, 'Jets', 124, 'B'],
            [1, '2026-11-01', 1, None, 'Jets', 124, 'B'],
        ]
        rows = list(movements(events, {'5':'Raiders'}))
        self.assertEqual([(r['kind'],r['origin'],r['team'],r['period']) for r in rows], [
            ('fa',None,'Jets','s1'), ('fa','Jets','Jets','s1'),
            ('fa','Chiefs','Raiders','off'), ('trade','Raiders','Chiefs','s2'),
        ])

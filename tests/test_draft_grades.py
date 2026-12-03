import unittest

from mega.draft.analytics import build_pick_grade_scale, build_round1_entries
from scripts.generate_draft_rounds_recap import build_round_entries


def rookie(round_no, pick, ovr, dev='0', position='MIKE'):
    return {
        'rookieYear': '2027', 'draftRound': str(round_no), 'draftPick': str(pick),
        'playerBestOvr': str(ovr), 'devTrait': dev, 'position': position,
    }


class DraftGradeTests(unittest.TestCase):
    def test_shared_grade_uses_pick_cost_and_development(self):
        players = [
            rookie(1, 1, 80), rookie(1, 9, 75), rookie(1, 17, 71),
            rookie(1, 32, 77, '3'), rookie(2, 1, 73),
        ]
        scale = build_pick_grade_scale(players, 2027)
        early = scale.grade(1, 1, 77, '3', 'MIKE')
        late = scale.grade(1, 32, 77, '3', 'MIKE')
        self.assertEqual((early.score, early.label), (5, 'A−'))
        self.assertEqual((late.benchmark, late.dev_bonus, late.score, late.label), (74, 8, 11, 'A+'))
        for dev, label in [('0', 'B+'), ('1', 'A−'), ('2', 'A'), ('3', 'A+')]:
            with self.subTest(dev=dev):
                self.assertEqual(scale.grade(1, 32, 77, dev, 'MIKE').label, label)

        class_cards = build_round1_entries(players, {}, year=2027)
        round_cards = build_round_entries(players, {}, year=2027, rounds=[1])
        self.assertEqual(class_cards[-2]['grade'], late)
        self.assertEqual(round_cards[1][-1]['grade'], late)
        self.assertIsNone(scale.grade(1, 32, 0, '3', 'MIKE'))

    def test_benchmarks_never_rise_and_specialists_use_veteran_floor(self):
        players = [
            rookie(3, 1, 68), rookie(4, 1, 70), rookie(4, 2, 81, position='K'),
            {'rookieYear': '2025', 'position': 'K', 'isActive': 'True', 'playerBestOvr': '79'},
            {'rookieYear': '2025', 'position': 'K', 'isActive': 'True', 'isFreeAgent': 'True',
             'playerBestOvr': '92'},
        ]
        scale = build_pick_grade_scale(players, 2027)
        self.assertEqual(scale.grade(3, 1, 68, '0', 'MIKE').benchmark, 70)
        self.assertEqual(scale.grade(4, 1, 70, '0', 'MIKE').benchmark, 70)
        kicker = scale.grade(4, 2, 81, '0', 'K')
        self.assertEqual((kicker.benchmark, kicker.score, kicker.label), (79, 2, 'B'))

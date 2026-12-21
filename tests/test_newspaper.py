import unittest

from mega.experiments.newspaper import front_page, game_to_watch


def score(week, team, points, against, force=False):
    return dict(weekIndex=week, team=team, opponent="Hosts", teamScore=points,
                opponentScore=against, forceWin=force, allPlayWinPct=.8,
                allPlayW=4, allPlaySampleSize=5)


class NewspaperTests(unittest.TestCase):
    def test_no_future_or_forced_record(self):
        rows = [score(0, "One", 28, 20), score(0, "Forced", 45, 0, True),
                score(1, "Two", 29, 21), score(2, "Three", 60, 10)]
        lead = front_page(rows, 1)
        self.assertEqual((lead["kind"], lead["previous"], lead["team"]), ("record", 28, "Two"))
        self.assertEqual(lead["scores"], [["Two", 29]])
        self.assertIsNone(front_page(rows, 3))

    def test_shutout_and_fresh_headline(self):
        rows = [score(0,"A",10,0),score(0,"B",35,36)]
        self.assertEqual(front_page(rows,0)["kind"],"shutout")
        self.assertEqual(front_page(rows,0,"shutout")["kind"],"unlucky")

    def test_story_selection(self):
        for a,b,expected in [(30,31,"unlucky"),(41,1,"margin"),(24,16,"total")]:
            with self.subTest(a=a,b=b):
                self.assertEqual(front_page([score(0,"Side",a,b)],0)["kind"],expected)

    def test_combined_swing_excludes_draws_and_small_samples(self):
        def match(key, home, away, reliable=True):
            def values(a,b):
                return {"teams": {k:dict(reliable=reliable, playoffProbability=v)
                                  for k,v in [("A",a),("B",b)]}}
            return dict(id=key,home="A",away="B",outcomes={
                "H":values(home,0),"A":values(0,away),"T":values(1,1)})
        games = [match("one-sided",.4,.01),match("both",.25,.25),match("rare",.9,.9,False)]
        self.assertEqual(game_to_watch({"games":games})["id"], "both")
        self.assertIsNone(game_to_watch({"games":games[2:]}))

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import review_analytics as review


class TeamPortalTests(unittest.TestCase):
    def setUp(self):
        cache = tempfile.TemporaryDirectory()
        self.addCleanup(cache.cleanup)
        self.directory = Path(cache.name)
        patched = patch.object(review, "CACHE", self.directory)
        patched.start()
        self.addCleanup(patched.stop)
        self.target = self.directory / "portal/data.js"
        assets = review.ROOT / "mega/experiments/assets/teams.json"
        teams = json.loads(assets.read_text())
        self.reports = {key: {"weekIndex": 3, "rows": [{"team": t["names"][0]} for t in teams]}
                        for key in review.GROUPS["Команды"]}
        self.reports["allplay"]["rows"] *= 2
        self.metadata = {"exportWeekIndex": 3}

    def test_roundtrip_reports_and_logos(self):
        self.assertTrue(review.write_portal(self.reports, self.metadata))
        raw = self.target.read_text()
        self.assertTrue(raw.startswith("window.MEGA="))
        bundle = json.loads(raw.split("=", 1)[1].rstrip(";\n"))
        teams = bundle.pop("teams")
        self.assertEqual(self.reports, bundle)
        self.assertEqual(len({t["slug"] for t in teams}), 32)
        for team in teams:
            self.assertTrue((self.target.parent / "teams" / (team["slug"] + ".png")).is_file())

    def test_missing_module_removes_stale_bundle(self):
        review.write_portal(self.reports, self.metadata)
        del self.reports["gm"]
        self.assertFalse(review.write_portal(self.reports, self.metadata))
        self.assertFalse(self.target.exists())

    def test_wrong_week_or_duplicate_club(self):
        with self.assertRaisesRegex(ValueError, "week"):
            review.write_portal(self.reports, {"exportWeekIndex": 4})
        rows = self.reports["form"]["rows"]
        rows[-1] = rows[0]
        with self.assertRaisesRegex(ValueError, "team set"):
            review.write_portal(self.reports, self.metadata)
        self.assertFalse(self.target.exists())


class PortalSnapshotTests(unittest.TestCase):
    def test_newspaper_requires_every_scheduled_game(self):
        from mega.experiments.portal import complete_issue
        for played, scheduled, complete, expected in [
            (2, 16, False, False), (15, 16, True, False), (0, 0, True, False),
            (14, 14, True, True), (16, 16, True, True),
        ]:
            with self.subTest(played=played, scheduled=scheduled):
                self.assertEqual(complete_issue(dict(complete=complete, completedGames=played,
                                                     scheduledGames=scheduled)), expected)

    def test_artifact_hash_and_snapshot(self):
        import hashlib
        from mega.experiments.portal import verified_json
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "output").mkdir()
            (root / "data.json").write_bytes(b'["ok"]')
            digest = hashlib.sha256(b'["ok"]').hexdigest()
            (root / "output/build_manifest.json").write_text(json.dumps({
                "complete": True, "snapshotId": "A", "artifacts": {"data.json": digest}}))
            self.assertEqual(verified_json(root, "A", "data.json"), ["ok"])
            with self.assertRaises(ValueError):
                verified_json(root, "B", "data.json")
            (root / "data.json").write_bytes(b'["changed"]')
            with self.assertRaises(ValueError):
                verified_json(root, "A", "data.json")

    def test_draft_uses_only_cached_photos(self):
        import hashlib
        from mega.experiments.portal import cache_draft_images
        url = "https://ratings-images-prod.pulse.ea.com/madden-nfl-26/portraits/3378.png"
        logo = '<img class="team-logo" src="../teams/jax.png">'
        page = f'<img class="r1-photo" src="{url}" alt="Player" />' + logo
        with tempfile.TemporaryDirectory() as temp, patch("mega.experiments.portal.urlopen") as fetch:
            output = Path(temp)
            self.assertEqual(cache_draft_images(page, output, False), logo)
            name = hashlib.sha256(url.encode()).hexdigest()[:24] + ".png"
            (output / "portraits" / name).touch()
            self.assertEqual(cache_draft_images(page, output, False), page.replace(url, "../portraits/" + name))
            fetch.assert_not_called()

    def test_portal_payload_keeps_full_reports_intact(self):
        from mega.experiments.portal import portal_report
        row = dict(team="Jaguars", record={}, elo=None, rosterStrength=None, forecast=None, playerRatings=[1])
        history = {"versions": [{"weekIndex": 2, "rows": [row]}]}
        version = portal_report("history", history)["versions"][0]
        self.assertEqual(version["weekIndex"], 2)
        self.assertNotIn("playerRatings", version["rows"][0])
        self.assertEqual(row["playerRatings"], [1])
        rooting = {"rows": [1], "observations": [2], "games": [3], "teams": [4]}
        self.assertEqual(portal_report("rooting", rooting), {"games": [3], "teams": [4]})
        pair = dict(type="team_pair", period="all", entityA={}, entityB={}, wins=1, losses=0, ties=0, timeline=[])
        rivals = {"rows": [pair, dict(pair, period="season"), dict(pair, type="gm")]}
        self.assertEqual(portal_report("rivals", rivals)["rows"], [pair])

    def test_portrait_order(self):
        from mega.experiments.portal import image_candidates
        profile = {"custom_portrait_url": "https://a.espncdn.com/head.png", "portraitId": "21"}
        self.assertEqual([x for x, _ in image_candidates(profile)], ["NeonSportz", "Madden 27", "Madden 26"])
        self.assertEqual(list(image_candidates({"custom_portrait_url": "", "portraitId": "0"})), [])

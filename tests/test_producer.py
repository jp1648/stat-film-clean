import json
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import crew
import evidence
import review
import story
from paths import ROOT


class Tests(unittest.TestCase):
    def test_scoped_sdk_calls(self):
        log = {}
        called = []

        def search():
            called.append("lookup")
            return [{"id": "abc"}]

        def select(index):
            called.append(index)

        agent = crew.specialist("scout", "pick play", [search, select], log)
        self.assertEqual(log, {"scout": ["search", "select"]})
        self.assertEqual(list(agent.params_json_schema["properties"]), ["input"])
        crew.produce([agent])
        self.assertEqual(called, ["lookup", 0])

    def test_fail_closed(self):
        def reject():
            raise ValueError("Mismatch")

        def encode():
            self.fail("Must stop")

        log = {}
        with self.assertRaisesRegex(Exception, "Mismatch"):
            crew.produce(
                [
                    crew.specialist("checker", "test", [reject], log),
                    crew.specialist("editor", "encode", [encode], log),
                ]
            )

    def test_scope_and_clock(self):
        line = dict(game_id="01", player_id=2, day="2025-01-01", player="Test Player")
        row = dict(
            game_id="01",
            player_id=2,
            date=line["day"],
            title="Test Player scores",
            kind="dunk",
            quarter=4,
            clock="1:00",
            url="https://www.nba.com/watch/video/example",
        )
        play = dict(id="p", period=4, clock="1:00", tags=["dunk"], points=2, score=3)

        def match(**kw):
            return evidence.match_clips([{**row, **kw}], line, [play])

        self.assertFalse(match()[0]["in_cut"])
        self.assertEqual(match(player_id=3), [])
        for bad in [
            dict(clock="2:00"),
            dict(url="https://example.org/watch/video/test"),
            dict(title="Other athlete"),
        ]:
            with self.assertRaises(ValueError):
                match(**bad)

    def test_score_match(self):
        l = dict(home="UTA", away="NYK", home_score=88, away_score=87)
        event = {
            "competitions": [
                dict(
                    status=dict(type=dict(completed=True)),
                    competitors=[
                        dict(
                            team=dict(abbreviation="UTAH"), score="88", homeAway="home"
                        ),
                        dict(team=dict(abbreviation="NY"), score="87", homeAway="away"),
                    ],
                )
            ]
        }
        self.assertTrue(evidence.match(event, l))
        self.assertFalse(evidence.match(event, {**l, "home_score": 89}))

    def test_multiword_nickname(self):
        self.assertEqual(
            evidence.nickname({"home_name": "Portland Trail Blazers"}, "home"),
            "Trail Blazers",
        )

    def test_rank_ties(self):
        baseline = {k: 0 for k in evidence.METRICS}
        d = dict(
            line={**baseline, "pts": 20},
            prior=[{**baseline, "pts": p} for p in [9, 10, 20, 21]],
        )
        self.assertEqual(evidence.rank(d)[0]["tail"], 2)

    def test_shortlist_does_not_define_totals(self):
        line = dict(
            player="Test Player",
            team="A",
            home="A",
            home_name="Team A",
            away_name="Team B",
            home_score=92,
            away_score=91,
            pts=14,
            reb=0,
            ast=0,
        )
        all_plays = [dict(points=2, period=1) for _ in range(7)]
        draft = story.options(line, [], all_plays[:1], all_plays)[0]
        self.assertEqual(draft[1]["rows"][0], ("Q1", 14))


@unittest.skipUnless(
    os.getenv("FILM_TEST_RUN"), "Pass a finished run slug for integration checks"
)
class Integration(unittest.TestCase):
    def setUp(self):
        folder = ROOT / "media" / os.environ["FILM_TEST_RUN"]
        self.data = {p.stem: json.loads(p.read_text()) for p in folder.glob("*.json")}
        self.read = self.data.__getitem__
        review.check(self.read)

    def test_tampered_claim(self):
        self.data["claims"][0]["tail"] += 1
        with self.assertRaises(ValueError):
            review.check(self.read)

    def test_omitted_play(self):
        self.data["moments"].pop()
        with self.assertRaises(ValueError):
            review.check(self.read)

    def test_quarters(self):
        self.data["story"][1]["rows"][0][1] += 1
        with self.assertRaisesRegex(ValueError, "Quarter"):
            review.check(self.read)

    def test_scout_scope(self):
        self.assertEqual(
            self.data["state"]["tools"]["scout"], ["find_highlights", "shortlist"]
        )
        self.assertEqual(
            self.data["state"]["tools"]["analyst"],
            ["query_appearances", "select_claim"],
        )
        self.assertNotIn("query_appearances", self.data["state"]["tools"]["producer"])

    def test_wrong_box(self):
        self.data["source"]["stats"]["PTS"] = "-1"
        with self.assertRaises(ValueError):
            review.check(self.read)

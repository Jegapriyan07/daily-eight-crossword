import unittest, json, tempfile, subprocess, sys
from pathlib import Path
import news, creator, player, run, check_puzzle


class Engine(unittest.TestCase):
    def test_learning(self):
        f = lambda *scores: creator.learn(5, [dict(words_solved=i) for i in scores])
        self.assertEqual(f(5, 6, 5), 5)
        self.assertGreater(f(2, 4, 3), 5)
        self.assertLess(f(7, 8, 8), 5)
        self.assertEqual(len(set(run.TEST + run.TRAIN)), 8)

    def test_role_views(self):
        articles = news.load(run.TRAIN[0])
        for who in player.LIMITS:
            view = run.read(articles, who)
            for a, (title, terms) in zip(articles, view):
                self.assertEqual(title, news.tokens(a["title"]))
                self.assertEqual(
                    terms, a["terms"] if who == a["topic"] + "_fan" else {}
                )
            p = json.loads(
                (news.ROOT / "results/final-1.json").read_text(encoding="utf8")
            )
            visible = run.public(p["words"])
            for w in p["words"]:
                w.update(answer="Z" * len(w["answer"]), source={}, topic="other")
            self.assertEqual(visible, run.public(p["words"]))

    def test_streaks_and_statelessness(self):
        slots = {str(i): ("Find ____", [(i, 1), (i, 2), (i, 3)]) for i in range(10)}
        for who, n in player.LIMITS.items():
            blank = run.referee(who, slots, [], dict.fromkeys(slots, "XXX"))
            self.assertEqual(len(blank["attempts"]), n)
            self.assertTrue(blank["gave_up"])
            for repeat in range(2):
                agent = player.play(who, slots, [(["FIND", "CAT"], {})])
                next(agent)
                with self.assertRaises(StopIteration) as result:
                    for ok in [False, True] + n * [False]:
                        agent.send(ok)
                self.assertEqual(result.exception.value["words_solved"], 1)
                self.assertEqual(len(result.exception.value["attempts"]), n + 2)

    def test_end_to_end(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            subprocess.run(
                [sys.executable, str(news.ROOT / "run.py"), "--out", d], check=True
            )
            for f in out.glob("*.json"):
                self.assertEqual(
                    f.read_bytes(), (news.ROOT / "results" / f.name).read_bytes()
                )
                doc = json.loads(f.read_text(encoding="utf8"))
                if f.stem in ("evaluation", "improvement"):
                    continue
                self.assertEqual(
                    set(doc), {"grid", "puzzle_id", "news_date", "words", "plays"}
                )
                self.assertEqual(check_puzzle.check(doc), [])
                stories = news.load(doc["news_date"])
                for w in doc["words"]:
                    self.assertEqual(
                        set(w),
                        {
                            "id",
                            "direction",
                            "row",
                            "col",
                            "answer",
                            "clue",
                            "topic",
                            "source",
                        },
                    )
                    a = next(a for a in stories if a["url"] == w["source"]["url"])
                    self.assertEqual(
                        w["source"],
                        {k: a[k] for k in ("url", "published_date", "title")},
                    )
                    self.assertIn(
                        w["answer"], set(news.tokens(a["title"])) | set(a["terms"])
                    )
                    self.assertIn(
                        w["clue"].replace("____", w["answer"]).upper(),
                        [s.upper() for s in a["facts"]],
                    )
                    for other in doc["words"]:
                        self.assertNotIn(w["answer"], news.tokens(other["clue"]))
            stats = json.loads((out / "evaluation.json").read_text())
            self.assertEqual(stats["after"]["in_band"], 9)
            self.assertLess(
                stats["after"]["mean_band_distance"],
                stats["before"]["mean_band_distance"],
            )

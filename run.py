import json, argparse, subprocess, sys
from datetime import date, timedelta
from pathlib import Path
import news, player, creator, check_puzzle

TRAIN = ["2026-12-" + str(d) for d in (10, 14, 16, 18, 21)]
TEST = ["2026-12-22", "2026-12-29", "2026-12-30"]
FIRST = 2


def read(articles, persona):
    # Each specialist gets the same representation as running index() on the full
    # text. Headline-only readers never get body tokens, URLs or editorial notes.
    return [
        (
            news.tokens(a["title"]),
            a["terms"].copy() if persona == a["topic"] + "_fan" else {},
        )
        for a in articles
    ]


def referee(persona, slots, library, answers):
    agent = player.play(persona, slots, library)
    try:
        key, guess = next(agent)
        while True:
            key, guess = agent.send(guess == answers[key])
    except StopIteration as done:
        return done.value


def public(words):
    return {
        w["id"]: (
            w["clue"],
            creator.cells(
                w["row"], w["col"], int(w["direction"] == "down"), len(w["answer"])
            ),
        )
        for w in words
    }


def puzzle(day, q, key):
    articles = news.load(day)
    grid, words = creator.create(articles, q, day)
    slots = public(words)
    answers = {w["id"]: w["answer"] for w in words}
    plays = [referee(p, slots, read(articles, p), answers) for p in player.LIMITS]
    result = dict(puzzle_id=key, news_date=day, grid=grid, words=words, plays=plays)
    errors = check_puzzle.check(result)
    if errors:
        raise ValueError(errors)
    return result


def counts(p):
    return [v["words_solved"] for v in p["plays"]]


def write(file, obj):
    file.write_text(
        json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf8"
    )


def train(out):
    q = FIRST
    log = []
    for n, day in enumerate(TRAIN, 1):
        p = puzzle(day, q, "train-" + str(n))
        nxt = creator.learn(q, p["plays"])
        record = dict(
            round=n,
            date=day,
            scores=dict(zip(player.LIMITS, counts(p))),
            actual_headline_fills=sum(
                w["answer"] in news.tokens(w["source"]["title"]) for w in p["words"]
            ),
            headline_quota_before=q,
            headline_quota_after=nxt,
            action=(
                "increase headline coverage"
                if nxt > q
                else "increase depth" if nxt < q else "keep mix"
            ),
            plays=p["plays"],
        )
        print(day, counts(p), q, "->", nxt, flush=True)
        log.append(record)
        q = nxt
        write(out / f"train-{n}.json", p)
    write(out / "improvement.json", log)
    return q


def report(out, q, days):
    if set(days) & set(TRAIN) or len(set(days)) != 3:
        raise ValueError("Overlapping news days")
    rows = []
    for i, d in enumerate(days, 1):
        key = "final-" + str(i)
        after = puzzle(d, q, key)
        before = puzzle(d, FIRST, key)
        write(out / (key + ".json"), after)
        write(out / f"baseline-{i}.json", before)
        rows.append(dict(day=d, before=counts(before), after=counts(after)))
        print(rows[-1], flush=True)
    results = dict(
        personas=list(player.LIMITS), starting_quota=FIRST, frozen_quota=q, days=rows
    )
    for mode in ["before", "after"]:
        scores = [x for r in rows for x in r[mode]]
        results[mode] = dict(
            in_band=sum(5 <= v <= 6 for v in scores),
            mean_band_distance=sum(max(5 - v, v - 6, 0) for v in scores) / len(scores),
        )
    print(results["before"], results["after"])
    write(out / "evaluation.json", results)
    subprocess.run(
        [
            sys.executable,
            str(news.ROOT / "check_puzzle.py"),
            *map(str, sorted(out.glob("final-*.json"))),
        ],
        check=True,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=Path("results"))
    parser.add_argument("--submit", type=date.fromisoformat)
    parser.add_argument("--train-only", action="store_true")
    args = parser.parse_args()
    days = TEST.copy()
    if args.submit:
        day = (args.submit - timedelta(days=1)).isoformat()
        if day in TRAIN + days[:2]:
            raise ValueError("Day already used")
        if not (news.ROOT / "news" / (day + ".json")).exists():
            news.fresh(day)
        days[-1] = day
    args.out.mkdir(exist_ok=True, parents=True)
    quota = train(args.out)
    if not args.train_only:
        report(args.out, quota, days)

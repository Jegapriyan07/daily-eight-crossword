"""Select grounded fills and pack them into a connected, legal 9x9."""

from collections import Counter, namedtuple
import random, re
from news import tokens

Entry = namedtuple("Entry", "word clue topic article easy")
STOP = set(
    "INSIDE LATEST GIVEN VINTAGE SETS ACCORDING EARLIER DURING TIMES YEAR THE AND THAT WAS HIS HER FOR FROM THIS WITH HAS HAVE AFTER ITS WHO WILL WERE HAD BUT ARE OUT WHY NOT HOW THEIR NEW FIRST SAID BEFORE TWO THREE ONE TOP OVER UNDER LAST NEAR BEEN ALSO AMID NEXT GROUP SET ONLY NOW MORE MADE COULD ABOUT OTHER EARLY".split()
)


def candidates(articles):
    for i, a in enumerate(articles):
        title = set(tokens(a["title"]))
        for sentence in a["facts"]:
            for word in sorted(set(tokens(sentence))):
                if not 3 <= len(word) <= 9 or word in STOP:
                    continue
                if word not in title and word not in a["terms"]:
                    continue
                if word not in title and not any(
                    x.upper() == word and x[0].isupper()
                    for x in re.findall("[A-Za-z]+", sentence)
                ):
                    continue
                clue = re.sub(
                    r"\b" + word + r"\b", "____", sentence, count=1, flags=re.I
                )
                if word in re.sub("[^A-Z]", "", clue.upper()) or "____" not in clue:
                    continue
                if len(set(tokens(clue)) & title - STOP) < 1 and word in title:
                    continue
                yield Entry(word, clue, a["topic"], i, word in title)


def cells(r, c, d, n):
    return tuple((r + d * k, c + (1 - d) * k) for k in range(n))


def fits(board, r, c, d, word):
    dr, dc = d, 1 - d
    if min(r, c) < 0 or r + dr * len(word) > 9 or c + dc * len(word) > 9:
        return
    if (r - dr, c - dc) in board or (r + dr * len(word), c + dc * len(word)) in board:
        return
    path = cells(r, c, d, len(word))
    for (y, x), ch in zip(path, word):
        if (y, x) in board:
            if board[y, x] != (ch, 1 - d):
                return
        elif (y + dc, x + dr) in board or (y - dc, x - dr) in board:
            return
    return path


def create(data, quota, day):
    pool = list(candidates(data))
    rng = random.Random(day)
    # No player simulations in search. Every added slot must cross an existing one.
    best = None
    for _ in range(700):
        board = {}
        placed = []
        used = set()
        blocked = set()
        mix = Counter()
        sources = Counter()
        easy = 0
        for j in range(8):
            options = [
                e
                for e in pool
                if e.word not in used | blocked
                and not used.intersection(tokens(e.clue))
                and sources[e.article] < 2
            ]

            def priority(e):
                missing = quota - easy if e.easy else 8 - quota - j + easy
                return (
                    missing > 0,
                    mix[e.topic] == 0,
                    sources[e.article] == 0,
                    mix[e.topic, e.easy] == 0,
                    rng.random() + 0.04 * len(e.word),
                )

            for e in sorted(options, key=priority, reverse=True):
                if not j:
                    starts = [(rng.randint(2, 6), rng.randint(0, 9 - len(e.word)), 0)]
                else:
                    starts = [
                        (y - (1 - z) * k, x - z * k, 1 - z)
                        for (y, x), (ch, z) in board.items()
                        if z != 2
                        for k, v in enumerate(e.word)
                        if ch == v
                    ]
                    rng.shuffle(starts)
                for r, c, d in starts:
                    path = fits(board, r, c, d, e.word)
                    if path:
                        break
                else:
                    continue
                for p, ch in zip(path, e.word):
                    board[p] = (ch, 2 if p in board else d)
                placed.append((r, c, d, e))
                used.add(e.word)
                blocked.update(tokens(e.clue))
                easy += e.easy
                mix[e.topic] += 1
                mix[e.topic, e.easy] += 1
                sources[e.article] += 1
                break
            else:
                break
        if len(placed) < 8:
            continue
        diversity = len({e.topic for *_, e in placed})
        detail = len({e.topic for *_, e in placed if not e.easy})
        score = (-abs(easy - quota), diversity, detail, len(sources), len(board))
        if best is None or score > best[0]:
            best = (score, board, placed)
        if score[:3] == (0, 3, min(3, 8 - quota)) and len(sources) >= min(6, len(data)):
            break
    if not best:
        raise ValueError("No legal fill. Add more independent stories for " + day)
    _, board, placed = best
    grid = ["".join(board.get((r, c), "#")[0] for c in range(9)) for r in range(9)]
    starts = sorted({(r, c) for r, c, d, e in placed})
    words = []
    for r, c, d, e in sorted(placed):
        src = {k: data[e.article][k] for k in ("title", "url", "published_date")}
        words.append(
            dict(
                id=str(starts.index((r, c)) + 1) + "AD"[d],
                direction=("across", "down")[d],
                row=r + 1,
                col=c + 1,
                answer=e.word,
                clue=e.clue,
                topic=e.topic,
                source=src,
            )
        )
    return grid, words


def learn(quota, plays):
    # Only observed play enters this update. No access to articles or solution.
    errors = [
        max(5 - p["words_solved"], 0) - max(p["words_solved"] - 6, 0) for p in plays
    ]
    delta = round(sum(errors) / 3)
    if not delta and sum(errors):
        delta = 1 if sum(errors) > 0 else -1
    return min(7, max(1, quota + max(-2, min(2, delta))))

"""Frozen reader. No imports from the creator, no answer keys or source metadata."""

from news import tokens
from math import log1p

LIMITS = {"sports_fan": 3, "entertainment_fan": 4, "current_affairs_fan": 6}
STOP = set(
    "BEFORE VERY ALSO MORE INSIDE WHEN ONLY JUST THAN INTO NEAR LIKE OVER UNDER SETS SAYS WILL YEAR LAST DOES NOW OFF SOME WHAT THIS DOWN THAT THEN GIVES HAVE BEEN AGAINST WOULD THE AND THAT WAS HIS HER FOR FROM THIS WITH HAS HAVE AFTER ITS WHO WILL WERE HAD BUT ARE OUT WHY NOT HOW THEIR".split()
)


def predict(clue, pattern, library):
    terms = set(tokens(clue)) - STOP
    left, right = map(tokens, clue.split("____", 1))
    best = (0, "")
    for title, body in library:
        anchor = len(terms.intersection(title))
        context = sum(1 for t in terms if t in body and t not in title)
        if not anchor and context < 2:
            continue
        for word in set(title).union(body):
            if len(word) != len(pattern) or word in terms or word in STOP:
                continue
            if any(x != "?" and x != y for x, y in zip(pattern, word)):
                continue
            # Prefer phrases that preserve the neighbours of the blank.
            adjacency = max(
                (
                    int(bool(left and i and left[-1] == title[i - 1]))
                    + int(
                        bool(right and i + 1 < len(title) and right[0] == title[i + 1])
                    )
                    for i, t in enumerate(title)
                    if t == word
                ),
                default=0,
            )
            score = anchor * 3 + context + 5 * adjacency
            if not adjacency and word in title:
                peers = {
                    v for v in title if len(v) == len(pattern) and v not in terms | STOP
                }
                score -= max(0, len(peers) - 1) * 1.4
            score += 3 if word in title else min(2.5, log1p(body[word]) / 1.6)
            score += 2 * sum(x != "?" for x in pattern)
            best = max(best, (score, word))
    return best


def play(persona, slots, library):
    todo = dict(slots)
    letters = {}
    attempts = []
    solved = streak = 0
    while todo and streak < LIMITS[persona]:
        options = []
        for key, (clue, cells) in todo.items():
            pattern = "".join(letters.get(pos, "?") for pos in cells)
            score, guess = predict(clue, pattern, library)
            options.append((score, key, guess))
        _, key, guess = max(options)
        _, cells = todo.pop(key)
        attempts.append(dict(word=key, guess=guess))
        if (yield key, guess):
            solved += 1
            streak = 0
            letters.update(zip(cells, guess))
        else:
            streak += 1
    return dict(
        persona=persona,
        attempts=attempts,
        gave_up=streak >= LIMITS[persona],
        words_solved=solved,
    )

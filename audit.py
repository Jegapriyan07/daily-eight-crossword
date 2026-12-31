"""Rebuild local term counts from publisher pages. Fail loudly on drift."""

import news, run
from sys import argv

for day in argv[1:] or run.TRAIN + run.TEST:
    stories = news.load(day)
    for a in stories:
        current = news.index(a["url"], day, a["facts"])
        if current != a:
            raise ValueError("Published page changed: " + a["url"])
    print(day, len(stories), "article indexes matched")

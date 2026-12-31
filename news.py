"""Turn published Guardian reporting into fixed lexical features for offline replay."""

import re, html, json, subprocess
from collections import Counter
from pathlib import Path
from datetime import date
from urllib.parse import urlsplit

TOPICS = dict(
    sport="sports",
    football="sports",
    film="entertainment",
    music="entertainment",
    world="current_affairs",
    politics="current_affairs",
    business="current_affairs",
    technology="current_affairs",
)
TOPICS["us-news"] = "current_affairs"
ROOT = Path(__file__).resolve().parent


def tokens(text):
    return re.findall(r"\b[A-Za-z]+\b", text.upper())


def read_page(url):
    if urlsplit(url).netloc != "www.theguardian.com" or not url.startswith("https://"):
        raise ValueError(url)
    path = ROOT / "cache" / url.split("/")[-1]
    if not path.exists():
        path.parent.mkdir(exist_ok=True)
        data = subprocess.check_output(["curl", "-fsS", "--max-time", "35", url])
        path.write_bytes(data)
    return path.read_text(encoding="utf8")


def index(url, day, notes=()):
    raw = read_page(url)
    stamp = re.search(r'"datePublished"\s*:\s*"([^"]+)"', raw)[1]
    if stamp[:10] != day:
        raise ValueError((day, stamp))
    title = html.unescape(re.search('og:title" content="([^"]+)', raw)[1])
    body = raw.partition("<article ")[2].partition("</article>")[0]
    paras = [
        html.unescape(re.sub("<[^>]+>", "", p))
        for p in re.findall(r"<p(?:\s[^>]*)?>(.*?)</p>", body, re.S)
    ]
    full = " ".join(paras)
    if len(full) < 400:
        raise ValueError("Insufficient article text")
    # Collapse the whole article to unordered term counts. Boost names and lead terms.
    counts = Counter(tokens(full))
    counts.update(tokens(full[:450]) * 2)
    counts.update(w.upper() for w in re.findall(r"\b[A-Z][a-zA-Z]+\b", full))
    return dict(
        title=title,
        url=url,
        published_date=stamp[:10],
        timestamp=stamp,
        topic=TOPICS[url.split("/")[3]],
        facts=list(notes),
        terms={w: counts[w] for w in sorted(counts) if 3 <= len(w) <= 9},
    )


def save(day, items):
    path = ROOT / "news" / (day + ".json")
    with path.open("x", encoding="utf8") as f:
        json.dump(items, f, ensure_ascii=False, indent=1)


def fresh(day):
    """New date fallback. Headlines and lead fragments provide automatic cloze prompts."""
    d = date.fromisoformat(day)
    if d >= date.today():
        raise ValueError("Use a completed news day")
    month = "jan feb mar apr may jun jul aug sep oct nov dec".split()[d.month - 1]
    tag = f"{d.year}/{month}/{d.day:02d}"
    items = []
    for section in ["sport", "film", "world", "football", "music", "business"]:
        url = f"https://www.theguardian.com/{section}/{tag}/all"
        try:
            raw = subprocess.check_output(
                ["curl", "-fsS", "--max-time", "25", url]
            ).decode()
        except subprocess.CalledProcessError:
            continue
        links = dict.fromkeys(
            re.findall(
                'href="(?:https://www.theguardian.com)?(/'
                + section
                + "/"
                + tag
                + '/[a-z0-9-]+)"',
                raw,
            )
        )
        for link in list(links)[:4]:
            try:
                a = index("https://www.theguardian.com" + link, day)
            except (ValueError, TypeError, subprocess.CalledProcessError):
                continue
            a["facts"] = [a["title"]]
            # Short snippets only. Do not redistribute articles.
            body = (
                read_page(a["url"]).partition("<article ")[2].partition("</article>")[0]
            )
            lead = re.search(r"<p(?:\s[^>]*)?>(.*?)</p>", body, re.S)
            if lead:
                words = html.unescape(re.sub("<[^>]+>", "", lead[1])).split()
                if len(words) >= 8:
                    a["facts"].append(" ".join(words[:10]) + " …")
            items.append(a)
            if sum(i["topic"] == a["topic"] for i in items) >= 4:
                break
    if len(set(a["topic"] for a in items)) != 3 or len(items) < 8:
        raise ValueError("Not enough dated articles. Retry or use a reviewed feed.")
    save(day, items)


def load(day):
    data = json.loads((ROOT / "news" / (day + ".json")).read_text(encoding="utf8"))
    for a in data:
        if a["published_date"] != day or a["timestamp"][:10] != day or not a["terms"]:
            raise ValueError("Source mismatch")
        if a["topic"] != TOPICS[a["url"].split("/")[3]]:
            raise ValueError("Topic mismatch")
    return data

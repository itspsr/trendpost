"""Use twitter-text v3 rules for URLs, normalization and emoji sequences."""

import regex
from twitter_text import extract_urls_with_indices, parse_tweet

from trendpost.ranking.topics import STOP


def count(text: str) -> int:
    return parse_tweet(text).weightedLength


def valid(text: str) -> bool:
    return bool(text.strip()) and parse_tweet(text).valid


def tags(title: str, preferred: list[str]) -> str:
    words = regex.findall(r"\p{L}[\p{L}\p{M}\p{N}]*", title)
    pool = [w for w in words if len(w) > 2 and w.lower() not in STOP]
    candidates = [p.strip("#") for p in preferred if p.strip("#").casefold() in title.casefold()]
    candidates.extend(w if any(c.isupper() for c in w[1:]) else w.capitalize() for w in pool)
    clean = list(
        dict.fromkeys(t for t in candidates if regex.fullmatch(r"\p{L}[\p{M}\p{L}\p{N}_]{0,30}", t))
    )
    return " ".join("#" + t for t in clean[:2]) or "#Trending"


def compose(body: str, hashtags: str, url: str, trim: bool = True) -> str:
    body = body.strip()
    tagged = f"{body} {hashtags}"
    linked = f"{tagged} {url}"
    if valid(linked):
        return linked
    if not trim or valid(tagged):
        return tagged
    words = body.split()
    while words:
        words.pop()
        text = " ".join(words) + "… " + hashtags
        if words and valid(text):
            return text
    return "Trending " + hashtags


def clean_body(text: str) -> bool:
    return bool(text.strip()) and "#" not in text and not extract_urls_with_indices(text)

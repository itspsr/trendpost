"""Greedy deterministic clustering with normalized, inspectable score components."""

import logging
import math
import os
import re
from datetime import datetime
from typing import Iterable

from pydantic import BaseModel
from rapidfuzz.fuzz import token_sort_ratio

from trendpost.collectors.base import Item, recent
from trendpost.config import Settings
from trendpost.http import key, post

RISK = r"\b(death|deaths|dead|dies|died|killed|killings?|murder\w*|attack\w*|rape|shooting|war|bomb\w*|fatal\w*|traged\w*|disaster|earthquake|crash|lawsuit|trial|court|alleg\w*|rumou?r\w*|unverified|hate|racis\w*|nsfw|porn\w*|suicide)\b|हत्या|मौत|हिंसा|अफवाह"
STOP = frozenset(
    "the a an in on to at with and for of from by is as this what why how news new after over".split()
)


def tokens(text: str) -> set[str]:
    return set(re.findall(r"[^\W_]+", text.casefold())) - STOP


class Topic(BaseModel):
    items: list[Item]
    score: float
    parts: dict[str, float]
    flagged: bool


def vectors(items: list[Item], model: str) -> list[list[float]]:
    output = []
    for i in range(0, len(items), 64):
        batch = items[i : i + 64]
        data = post(
            "https://api.openai.com/v1/embeddings",
            {"model": model, "input": [x.title for x in batch]},
            {"Authorization": "Bearer " + key("OPENAI_API_KEY")},
        )
        rows = sorted(data["data"], key=lambda r: r["index"])
        if len(rows) != len(batch):
            raise ValueError("Incomplete embedding response")
        output.extend(r["embedding"] for r in rows)
    return output


def rank(items: Iterable[Item], s: Settings, now: datetime) -> list[Topic]:
    rows = sorted(
        (i for i in items if recent(i, now)),
        key=lambda i: (-i.published_at.timestamp(), i.title, str(i.url)),
    )
    unique = {(i.source, str(i.url), i.title): i for i in reversed(rows)}
    rows = list(reversed(unique.values()))
    vec = []
    if rows and s.embeddings_model and os.getenv("OPENAI_API_KEY"):
        try:
            vec = vectors(rows, s.embeddings_model)
        except (ValueError, KeyError, TypeError):
            logging.warning("Embeddings unavailable. Using title similarity.")
    groups: list[list[int]] = []
    terms = [tokens(i.title) for i in rows]
    for idx, item in enumerate(rows):
        for group in groups:
            j = group[0]
            overlap = len(terms[idx] & terms[j]) / max(1, len(terms[idx] | terms[j]))
            semantic = bool(vec) and sum(a * b for a, b in zip(vec[idx], vec[j])) >= 0.88
            if (
                semantic
                or overlap >= 0.65
                or (
                    overlap >= 0.3
                    and token_sort_ratio(item.title.lower(), rows[j].title.lower()) >= 80
                )
            ):
                group.append(idx)
                break
        else:
            groups.append([idx])
    topics = []
    for group in groups:
        members = [rows[i] for i in group]
        # Prefer a reported headline over a bare popularity signal.
        members.sort(key=lambda i: i.source in {"Google Trends", "Wikipedia pageviews", "Reddit"})
        material = " ".join(i.title + " " + i.summary for i in members)
        flagged = any(i.sensitive for i in members) or bool(re.search(RISK, material, re.I))
        if s.safe_mode and flagged:
            continue
        ceilings = {"Wikipedia pageviews": 6, "Google Trends": 6, "Hacker News": 3}
        parts = dict(
            recency=1 - (now - max(i.published_at for i in members)).total_seconds() / 86400,
            sources=min(len({i.source for i in members}) / 3, 1),
            popularity=max(
                min(1, math.log10(1 + i.popularity) / ceilings.get(i.source, 4)) for i in members
            ),
            niche=float(any(tokens(n) and tokens(n) <= tokens(material) for n in s.niches)),
        )
        score = 100 * sum(v * s.weights[k] for k, v in parts.items()) / sum(s.weights.values())
        topics.append(Topic(items=members, score=round(score, 2), parts=parts, flagged=flagged))
    return sorted(topics, key=lambda t: -t.score)[:5]

"""Isolate source failures and enforce one rolling window across all adapters."""

import logging
import os
from datetime import UTC, datetime

from trendpost.config import Settings
from trendpost.http import Web

from .base import Collector, Context, Item, recent
from .google import News, Trends
from .hackernews import HackerNews
from .reddit import Reddit
from .search import Search
from .wikipedia import Wikipedia


def gather(settings: Settings, now: datetime | None = None) -> tuple[list[Item], list[str]]:
    ctx = Context(settings, Web(), now or datetime.now(UTC))
    collectors: list[Collector] = [
        News(),
        Trends(),
        *(News(q) for q in settings.queries),
        HackerNews(),
        Wikipedia(),
        Reddit(),
    ]
    if os.getenv("SERPAPI_KEY"):
        collectors.append(Search())
    items = []
    warnings = []
    try:
        for adapter in collectors:
            try:
                items.extend(i for i in adapter.collect(ctx) if recent(i, ctx.now))
            except Exception as exc:
                msg = f"{type(adapter).__name__} unavailable ({type(exc).__name__})."
                warnings.append(msg)
                logging.warning(msg)
    finally:
        ctx.web.close()
    return items, warnings

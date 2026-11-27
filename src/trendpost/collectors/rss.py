"""Shared RSS parsing. A missing publication date is never replaced with now."""

import calendar
import html
import logging
import re
from datetime import UTC, datetime
from typing import Iterator
from urllib.parse import urlencode

import feedparser

from trendpost.collectors.base import Context, Item, recent


def plain(value: str) -> str:
    return " ".join(html.unescape(re.sub("<[^>]+>", " ", value)).split())


def feed(ctx: Context, url: str, source: str, **params: str) -> Iterator[Item]:
    parsed = feedparser.parse(ctx.web.get(url, **params))
    if parsed.bozo and not parsed.entries:
        raise ValueError("Unreadable feed")
    for row in parsed.entries[:50]:
        try:
            date = row.get("published_parsed")
            if not date:
                continue
            volume = str(row.get("ht_approx_traffic", "")).replace(",", "").rstrip("+")
            link = row.get("link")
            if source == "Google Trends" and not link:
                link = "https://trends.google.com/trends/explore?" + urlencode(
                    {"geo": params.get("geo", "IN"), "q": row.title}
                )
            item = Item(
                title=plain(row.title),
                summary=plain(row.get("summary", ""))[:750],
                url=link,
                source=source,
                published_at=datetime.fromtimestamp(calendar.timegm(date), UTC),
                popularity=int(volume) if volume.isdigit() else 0,
            )
            if recent(item, ctx.now):
                yield item
        except (ValueError, AttributeError, OverflowError):
            logging.debug("Skipped malformed feed entry")

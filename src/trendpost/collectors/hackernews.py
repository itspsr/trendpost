"""Read bounded top-story candidates from the official Firebase API."""

import json
from datetime import UTC, datetime
from typing import Iterator

import requests

from trendpost.collectors.base import Context, Item, recent


class HackerNews:
    def collect(self, ctx: Context) -> Iterator[Item]:
        root = "https://hacker-news.firebaseio.com/v0"
        for ident in json.loads(ctx.web.get(root + "/topstories.json"))[:20]:
            try:
                row = json.loads(ctx.web.get(f"{root}/item/{int(ident)}.json"))
                if not row or row.get("type") != "story" or row.get("dead") or row.get("deleted"):
                    continue
                item = Item(
                    title=row["title"],
                    source="Hacker News",
                    url=row.get("url") or f"https://news.ycombinator.com/item?id={ident}",
                    published_at=datetime.fromtimestamp(row["time"], UTC),
                    popularity=row.get("score", 0),
                )
                if recent(item, ctx.now):
                    yield item
            except requests.HTTPError as exc:
                if exc.response is not None and exc.response.status_code == 429:
                    raise
            except (KeyError, ValueError, TypeError):
                continue

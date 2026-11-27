"""Timestamp the completed UTC measurement interval, not an article edit."""

import json
from datetime import timedelta
from typing import Iterator
from urllib.parse import quote

from trendpost.collectors.base import Context, Item, recent


class Wikipedia:
    def collect(self, ctx: Context) -> Iterator[Item]:
        end = ctx.now.replace(hour=0, minute=0, second=0, microsecond=0)
        date = (end - timedelta(days=1)).strftime("%Y/%m/%d")
        url = f"https://wikimedia.org/api/rest_v1/metrics/pageviews/top/en.wikipedia/all-access/{date}"
        for row in json.loads(ctx.web.get(url))["items"][0]["articles"][:30]:
            page = row["article"]
            if ":" in page or page == "Main_Page":
                continue
            item = Item(
                title=page.replace("_", " "),
                summary=f"Among English Wikipedia’s most viewed pages for {date} UTC.",
                url="https://en.wikipedia.org/wiki/" + quote(page),
                source="Wikipedia pageviews",
                published_at=end,
                popularity=row["views"],
            )
            if recent(item, ctx.now):
                yield item

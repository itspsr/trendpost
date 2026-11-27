"""Optional SerpAPI Google News engine. Only accept absolute ISO timestamps."""

import json
from datetime import datetime
from typing import Iterator

from trendpost.collectors.base import Context, Item, recent
from trendpost.http import key


class Search:
    def collect(self, ctx: Context) -> Iterator[Item]:
        data = json.loads(
            ctx.web.get(
                "https://serpapi.com/search.json",
                engine="google_news",
                q=" OR ".join(ctx.settings.queries or ctx.settings.niches) or "news",
                api_key=key("SERPAPI_KEY"),
            )
        )
        for row in data.get("news_results", []):
            for entry in row.get("stories", [row]):
                try:
                    item = Item(
                        title=entry["title"],
                        url=entry["link"],
                        source="Google News",
                        published_at=datetime.fromisoformat(entry["iso_date"]),
                    )
                    if recent(item, ctx.now):
                        yield item
                except (ValueError, KeyError):
                    continue

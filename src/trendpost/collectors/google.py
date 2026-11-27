"""Google Trends and localized Google News RSS."""

from typing import Iterator

from trendpost.collectors.base import Context, Item
from trendpost.collectors.rss import feed


class Trends:
    def collect(self, ctx: Context) -> Iterator[Item]:
        regions = ["IN", "US"] if ctx.settings.region == "global" else [ctx.settings.region]
        for region in regions:
            yield from feed(
                ctx, "https://trends.google.com/trending/rss", "Google Trends", geo=region
            )


class News:
    def __init__(self, query: str = "") -> None:
        self.query = query

    def collect(self, ctx: Context) -> Iterator[Item]:
        region = "US" if ctx.settings.region == "global" else ctx.settings.region
        args = dict(hl=f"en-{region}", gl=region, ceid=f"{region}:en")
        path = "/search" if self.query else ""
        if self.query:
            args["q"] = self.query + " when:1d"
        yield from feed(ctx, "https://news.google.com/rss" + path, "Google News", **args)

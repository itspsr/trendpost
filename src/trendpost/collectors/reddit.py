"""Opt-in public subreddit Atom feeds, sequential and paced."""

import os
import re
import time
from typing import Iterator

from trendpost.collectors.base import Context, Item
from trendpost.collectors.rss import feed


class Reddit:
    def collect(self, ctx: Context) -> Iterator[Item]:
        for sub in ctx.settings.subreddits:
            if not os.getenv("TRENDPOST_USER_AGENT"):
                raise ValueError("Reddit requires a configured User-Agent")
            if re.fullmatch(r"[A-Za-z0-9_]{2,21}", sub):
                time.sleep(2)
                yield from feed(ctx, f"https://www.reddit.com/r/{sub}/new.rss", "Reddit")

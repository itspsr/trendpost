"""Exercise adapter parsing and cache reuse with offline records."""

import json
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import Mock

import pytest

from trendpost.collectors.base import Context
from trendpost.collectors.google import News, Trends
from trendpost.collectors.hackernews import HackerNews
from trendpost.collectors.reddit import Reddit
from trendpost.collectors.search import Search
from trendpost.collectors.wikipedia import Wikipedia
from trendpost.config import Settings
from trendpost.http import Web


def context(web: Mock) -> Context:
    return Context(Settings(), web, datetime(2026, 1, 4, 12, tzinfo=UTC))


@pytest.mark.parametrize("collector", [News(), Trends(), Reddit()])
def test_feed(collector: News | Trends | Reddit, monkeypatch: pytest.MonkeyPatch) -> None:
    web = Mock()
    entries = "".join(
        f"<item><title>Space science</title><link>https://example.org/{d}</link><pubDate>{d} Jan 2026 11:00:00 GMT</pubDate></item>"
        for d in (2, 4, 5)
    )
    web.get.return_value = f"<rss version='2.0'><channel>{entries}</channel></rss>".encode()
    ctx = context(web)
    ctx.settings.subreddits = ["science"]
    monkeypatch.setenv("TRENDPOST_USER_AGENT", "test")
    monkeypatch.setattr("trendpost.collectors.reddit.time.sleep", lambda seconds: None)
    rows = list(collector.collect(ctx))
    assert len(rows) == 1 and rows[0].published_at.day == 4


def test_hn() -> None:
    web = Mock()
    ctx = context(web)
    web.get.side_effect = [
        b"[12]",
        json.dumps(
            dict(title="Open science", score=42, time=ctx.now.timestamp(), type="story")
        ).encode(),
    ]
    assert list(HackerNews().collect(ctx))[0].popularity == 42


def test_wikipedia() -> None:
    web = Mock()
    web.get.return_value = b'{"items":[{"articles":[{"article":"Main_Page","views":900},{"article":"Chess","views":300}]}]}'
    rows = list(Wikipedia().collect(context(web)))
    assert len(rows) == 1 and rows[0].published_at.hour == 0
    assert web.get.call_args.args[0].endswith("/2026/01/03")


def test_search(monkeypatch: pytest.MonkeyPatch) -> None:
    web = Mock()
    monkeypatch.setenv("SERPAPI_KEY", "fixture")
    web.get.return_value = b'{"news_results":[{"title":"Science","iso_date":"2026-01-04T10:00:00Z","link":"https://example.org"}]}'
    assert len(list(Search().collect(context(web)))) == 1


def test_cache(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    web = Web(tmp_path / "http.db")
    get = Mock(return_value=Mock(content=b"feed", status_code=200))
    monkeypatch.setattr(web.session, "get", get)
    try:
        assert web.get("https://example.org") == web.get("https://example.org") == b"feed"
        assert get.call_count == 1
    finally:
        web.close()

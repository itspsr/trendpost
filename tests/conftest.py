"""Make accidental network calls fail in every test."""

from datetime import UTC, datetime

import pytest
import requests

from trendpost.collectors.base import Item
from trendpost.config import Settings
from trendpost.ranking.topics import Topic, rank


@pytest.fixture(autouse=True)
def offline(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delattr(requests.sessions.Session, "request")
    for name in (
        "OPENAI_API_KEY",
        "GEMINI_API_KEY",
        "ANTHROPIC_API_KEY",
        "SERPAPI_KEY",
        "X_USER_ACCESS_TOKEN",
    ):
        monkeypatch.delenv(name, raising=False)


@pytest.fixture
def item() -> Item:
    return Item(
        title="Cricket academy opens in Patna",
        summary="The academy opened in Patna.",
        source="Google News",
        url="https://example.org/news",
        published_at=datetime.now(UTC),
    )


@pytest.fixture
def topic(item: Item) -> Topic:
    return rank([item], Settings(), datetime.now(UTC))[0]

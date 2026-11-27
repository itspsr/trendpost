"""Regression tests for weighted length, grounding, packaging and paid writes."""

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import Mock

import pytest
from PIL import Image
from pydantic import ValidationError

from trendpost.collectors.base import Item
from trendpost.config import Settings
from trendpost.imaging.render import alt
from trendpost.llm.writer import Drafts, write
from trendpost.package import generate, intent
from trendpost.publishing import publish
from trendpost.ranking.topics import Topic, rank
from trendpost.xtext.formatting import compose, count, valid


@pytest.mark.parametrize(
    ("value", "weight"),
    [
        ("a" * 280, 280),
        ("👩‍💻", 2),
        ("🇮🇳", 2),
        ("日本", 4),
        ("भारत", 4),
        ("https://example.org/long/path", 23),
        ("a https://example.org/z", 25),
    ],
)
def test_weights(value: str, weight: int) -> None:
    assert count(value) == weight


def test_fallback() -> None:
    text = compose("several words " * 190, "#Cricket", "https://example.org/x")
    assert valid(text) and text.endswith("#Cricket")
    assert "%23" in intent(text)
    assert len(alt("Image of " + "a long phrase " * 200)) < 420
    assert not alt("Image of a bird").lower().startswith("image of")


def test_rank(item: Item) -> None:
    now = datetime.now(UTC)
    other = item.model_copy(update=dict(source="Reddit"))
    old = item.model_copy(update=dict(published_at=now - timedelta(days=2)))
    future = item.model_copy(update=dict(published_at=now + timedelta(minutes=1)))
    topics = rank([item, other, item, old, future], Settings(niches=["cricket"]), now)
    assert len(topics) == 1 and len(topics[0].items) == 2 and topics[0].parts["niche"] == 1
    risk = item.model_copy(update=dict(title="Court hearing"))
    assert not rank([risk], Settings(), now)
    assert rank([risk], Settings(safe_mode=False), now)[0].flagged


def test_writer(topic: Topic, monkeypatch: pytest.MonkeyPatch) -> None:
    with pytest.raises(ValidationError):
        Drafts.model_validate({"variants": [], "recommended": 3})
    evidence = topic.items[0].title
    good = json.dumps(
        {
            "variants": [
                dict(body=p + evidence, evidence=evidence)
                for p in ("News: ", "In focus: ", "Report: ")
            ],
            "recommended": 1,
        }
    )
    client = Mock()
    client.complete.side_effect = ["invalid", good]
    monkeypatch.setattr("trendpost.llm.writer.provider", lambda name: client)
    variants, index = write(topic, Settings(writer="ollama"))
    assert client.complete.call_count == 2 and index == 1 and all(valid(s) for s in variants)


def test_image_and_publish(topic: Topic, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    folder, pkg = generate(topic, Settings(image="openai"), tmp_path)
    assert pkg.image_provider == "card" and topic.items[0].title in pkg.alt_text
    with Image.open(folder / pkg.image) as image:
        assert image.size == (1200, 675)
    assert (folder / pkg.image).stat().st_size < 5_000_000
    assert json.loads((folder / "package.json").read_text("utf8"))["text"] == pkg.text
    api = Mock(side_effect=[{"data": {"id": "12"}}, {"data": {"id": "12"}}, {"data": {"id": "13"}}])
    monkeypatch.setenv("X_USER_ACCESS_TOKEN", "fixture")
    monkeypatch.setattr("trendpost.publishing.post", api)
    assert publish(folder, pkg, pkg.text, pkg.alt_text) == "13"
    assert api.call_args_list[1].args[1]["metadata"]["alt_text"]["text"] == pkg.alt_text
    with pytest.raises(ValueError, match="already"):
        publish(folder, pkg, pkg.text, pkg.alt_text)


def test_metadata_failure(topic: Topic, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    folder, pkg = generate(topic, Settings(), tmp_path)
    api = Mock(side_effect=[{"data": {"id": "12"}}, {"errors": [{}]}])
    monkeypatch.setenv("X_USER_ACCESS_TOKEN", "fixture")
    monkeypatch.setattr("trendpost.publishing.post", api)
    with pytest.raises(ValueError, match="metadata"):
        publish(folder, pkg, pkg.text, pkg.alt_text)
    assert api.call_count == 2

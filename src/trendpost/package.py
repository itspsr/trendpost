"""Commit complete packages by renaming a temporary directory on the same volume."""

import json
import shutil
import tempfile
import uuid
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlencode

from pydantic import BaseModel, Field

from trendpost.collectors.base import recent
from trendpost.config import Settings
from trendpost.imaging.render import render
from trendpost.llm.writer import write
from trendpost.ranking.topics import Topic
from trendpost.xtext.formatting import valid


class Package(BaseModel):
    text: str
    variants: list[str]
    recommended: int
    alt_text: str = Field(min_length=1, max_length=419)
    image: str = "image.jpg"
    image_provider: str
    source: str
    topic: Topic


def intent(text: str) -> str:
    return "https://x.com/intent/post?" + urlencode({"text": text})


def generate(topic: Topic, s: Settings, root: Path = Path("output")) -> tuple[Path, Package]:
    now = datetime.now(UTC)
    if not all(recent(i, now) for i in topic.items):
        raise ValueError("Source window expired. Fetch trends again.")
    variants, idx = write(topic, s)
    if not all(valid(v) for v in variants):
        raise ValueError("Invalid final post. Review the source title.")
    parent = root / now.date().isoformat()
    parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=".draft-", dir=parent))
    dest = parent / uuid.uuid4().hex
    try:
        description, kind = render(topic.items[0], s, stage / "image.jpg")
        pkg = Package(
            text=variants[idx],
            variants=variants,
            recommended=idx,
            alt_text=description,
            image_provider=kind,
            source=str(topic.items[0].url),
            topic=topic,
        )
        (stage / "package.json").write_text(
            json.dumps(pkg.model_dump(mode="json"), ensure_ascii=False, indent=2), "utf8"
        )
        stage.rename(dest)
        return dest, pkg
    finally:
        if stage.exists():
            shutil.rmtree(stage)

"""Common source record, UTC window and collector contract."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Iterable, Protocol

from pydantic import AwareDatetime, BaseModel, Field, HttpUrl

from trendpost.config import Settings
from trendpost.http import Web


class Item(BaseModel):
    title: str = Field(min_length=1, max_length=1000)
    summary: str = ""
    url: HttpUrl
    source: str
    published_at: AwareDatetime
    popularity: int = Field(default=0, ge=0)
    sensitive: bool = False


@dataclass
class Context:
    settings: Settings
    web: Web
    now: datetime


class Collector(Protocol):
    def collect(self, ctx: Context) -> Iterable[Item]: ...


def recent(item: Item, now: datetime) -> bool:
    return now - timedelta(hours=24) <= item.published_at <= now

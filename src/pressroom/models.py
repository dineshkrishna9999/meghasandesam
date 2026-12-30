from dataclasses import dataclass
from datetime import date, datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, HttpUrl


class Origin(StrEnum):
    NEWSROOM = "newsroom"
    OFFICIAL = "official"
    COMMUNITY = "community"


class LeadStyle(StrEnum):
    BANNER = "banner"
    STANDARD = "standard"
    NONE = "none"


@dataclass(frozen=True, slots=True)
class Discussion:
    url: str
    points: int


@dataclass(frozen=True, slots=True)
class Article:
    title: str
    url: str
    publisher: str
    owner: str
    origin: Origin
    section: str
    published_at: datetime
    # Used only to compare articles. It is never published.
    summary: str = ""
    image_url: str | None = None
    discussion: Discussion | None = None


class _Published(BaseModel):
    model_config = ConfigDict(frozen=True)


class Link(_Published):
    title: str
    url: HttpUrl
    publisher: str
    origin: Origin
    published_at: datetime


class Image(_Published):
    url: HttpUrl
    publisher: str
    article_url: HttpUrl


class Story(_Published):
    section: str
    headline: Link
    coverage: tuple[Link, ...]
    image: Image | None
    newsroom_count: int
    discussion_url: HttpUrl | None
    discussion_points: int


class Edition(_Published):
    date: date
    built_at: datetime
    lead_style: LeadStyle
    stories: tuple[Story, ...]
    wire: tuple[Story, ...]


class Live(_Published):
    built_at: datetime
    stories: tuple[Story, ...]

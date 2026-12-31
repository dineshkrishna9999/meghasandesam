from dataclasses import dataclass
from datetime import date, datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, HttpUrl


class Origin(StrEnum):
    NEWSROOM = "newsroom"
    OFFICIAL = "official"
    COMMUNITY = "community"


class Topic(StrEnum):
    FIX_NOW = "Fix now"
    AI = "AI"
    RELEASES = "Releases"
    ARCHITECTURE = "Architecture"


class Severity(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ProjectKind(StrEnum):
    REPOSITORY = "repository"
    MODEL = "model"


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
    section: Topic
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
    section: Topic
    headline: Link
    coverage: tuple[Link, ...]
    image: Image | None
    newsroom_count: int
    discussion_url: HttpUrl | None
    discussion_points: int


class Alert(_Published):
    """A security problem in a package, with the version that fixes it."""

    package: str
    ecosystem: str
    severity: Severity
    summary: str
    url: HttpUrl
    # None means that no version is safe yet.
    fixed_in: str | None
    weekly_downloads: int | None
    is_malware: bool
    is_exploited: bool


class Project(_Published):
    """A new repository or AI model that many people like."""

    kind: ProjectKind
    name: str
    about: str
    url: HttpUrl
    likes: int


class Edition(_Published):
    date: date
    built_at: datetime
    alerts: tuple[Alert, ...]
    stories: tuple[Story, ...]
    projects: tuple[Project, ...]


class Live(_Published):
    built_at: datetime
    alerts: tuple[Alert, ...]
    stories: tuple[Story, ...]
    preview: Edition | None = None

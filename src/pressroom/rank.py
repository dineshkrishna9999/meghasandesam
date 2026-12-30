import math
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Final

from pressroom.models import Article, Discussion, Origin
from pressroom.vocabulary import describes_event

_NEWSROOM_WEIGHT: Final = 3.0
_EVENT_WEIGHT: Final = 1.2
_OFFICIAL_WEIGHT: Final = 1.0
_DISCUSSION_WEIGHT: Final = 1.5
# About this many points put a link on the Hacker News front page for a few hours.
_POPULAR_POINTS: Final = 200
_SECONDS_PER_DAY: Final = 86_400


@dataclass(frozen=True, slots=True)
class RankedStory:
    articles: tuple[Article, ...]
    newsroom_count: int
    discussion: Discussion | None
    score: float


def rank_stories(groups: Iterable[Sequence[Article]], now: datetime) -> list[RankedStory]:
    return sorted(
        (_score(group, now) for group in groups),
        key=lambda story: (-story.score, story.articles[0].title),
    )


def count_newsrooms(articles: Iterable[Article]) -> int:
    """Count independent newsrooms. Copies of one agency report count once."""
    newsroom = [article for article in articles if article.origin is Origin.NEWSROOM]
    owners = {article.owner for article in newsroom}
    headlines = {article.title.casefold() for article in newsroom}
    return min(len(owners), len(headlines))


def _score(articles: Sequence[Article], now: datetime) -> RankedStory:
    newsroom_count = count_newsrooms(articles)
    is_event = any(describes_event(article.title) for article in articles)
    is_official = any(article.origin is Origin.OFFICIAL for article in articles)
    newest = max(article.published_at for article in articles)
    discussions = [article.discussion for article in articles if article.discussion]
    discussion = max(discussions, key=lambda item: item.points, default=None)
    points = discussion.points if discussion else 0
    return RankedStory(
        articles=tuple(articles),
        newsroom_count=newsroom_count,
        discussion=discussion,
        score=_NEWSROOM_WEIGHT * math.log2(1 + max(1, newsroom_count))
        + _EVENT_WEIGHT * is_event
        + _OFFICIAL_WEIGHT * (is_event and is_official)
        + _DISCUSSION_WEIGHT * math.log2(1 + points / _POPULAR_POINTS)
        - (now - newest).total_seconds() / _SECONDS_PER_DAY,
    )

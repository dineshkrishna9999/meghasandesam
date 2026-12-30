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
_SECONDS_PER_DAY: Final = 86_400


@dataclass(frozen=True, slots=True)
class RankedStory:
    articles: tuple[Article, ...]
    newsroom_count: int
    discussion: Discussion | None
    score: float


def rank_stories(groups: Iterable[Sequence[Article]], now: datetime) -> list[RankedStory]:
    return sorted((_score(group, now) for group in groups), key=_sort_key)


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
    return RankedStory(
        articles=tuple(articles),
        newsroom_count=newsroom_count,
        discussion=max(discussions, key=lambda item: item.points, default=None),
        score=_NEWSROOM_WEIGHT * math.log2(1 + max(1, newsroom_count))
        + _EVENT_WEIGHT * is_event
        + _OFFICIAL_WEIGHT * (is_event and is_official)
        - (now - newest).total_seconds() / _SECONDS_PER_DAY,
    )


def _sort_key(story: RankedStory) -> tuple[float, int, str]:
    # Rounding lets discussion points decide between stories that are nearly equal.
    points = story.discussion.points if story.discussion else 0
    return -round(story.score, 1), -points, story.articles[0].title

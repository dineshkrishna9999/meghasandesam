from collections import Counter
from collections.abc import Iterable, Sequence, Set
from datetime import datetime, timedelta
from typing import Final

from pydantic import HttpUrl

from pressroom.config import PaperConfig
from pressroom.fetch import FeedEntry, HackerNewsPost
from pressroom.group import group_articles
from pressroom.models import (
    Alert,
    Article,
    Edition,
    Image,
    Link,
    Live,
    Origin,
    Project,
    Story,
    Topic,
)
from pressroom.normalize import to_articles
from pressroom.rank import RankedStory, rank_stories

NEWS_WINDOW: Final = timedelta(days=1)
_READING_WINDOW: Final = timedelta(days=7)

_MAX_STORIES: Final = 30
_MAX_PER_SECTION: Final = 8
_MAX_PER_PUBLISHER: Final = 3


def select_articles(
    entries: Sequence[FeedEntry],
    posts: Sequence[HackerNewsPost],
    config: PaperConfig,
    press_time: datetime,
    printed: Set[str],
) -> list[Article]:
    """Return the news of the day, and engineering posts of the week that were not printed yet."""
    since = press_time - NEWS_WINDOW
    news = to_articles(entries, posts, config, since, press_time)
    older = to_articles(entries, (), config, press_time - _READING_WINDOW, since)
    # A post about how a system works is still useful after a few days. Other old news is not.
    reading = [
        article
        for article in older
        if article.section is Topic.ARCHITECTURE
        and article.origin is Origin.OFFICIAL
        and str(HttpUrl(article.url)) not in printed
    ]
    return news + reading


def find_printed(editions: Iterable[Edition]) -> set[str]:
    """Return the address of every article and project in these editions."""
    printed: set[str] = set()
    for edition in editions:
        printed.update(str(project.url) for project in edition.projects)
        for story in edition.stories:
            printed.update(str(link.url) for link in (story.headline, *story.coverage))
    return printed


def build_edition(
    articles: Sequence[Article],
    alerts: tuple[Alert, ...],
    projects: tuple[Project, ...],
    press_time: datetime,
) -> Edition:
    stories = _pick(rank_stories(group_articles(articles), press_time))
    if not stories:
        raise ValueError("There are no stories to print")
    return Edition(
        date=press_time.date(),
        built_at=press_time,
        alerts=alerts,
        stories=tuple(map(_to_story, stories)),
        projects=projects,
    )


def build_live(articles: Sequence[Article], alerts: tuple[Alert, ...], now: datetime) -> Live:
    ranked = rank_stories(group_articles(articles), now)
    return Live(built_at=now, alerts=alerts, stories=tuple(map(_to_story, ranked)))


def _pick(ranked: Iterable[RankedStory]) -> list[RankedStory]:
    picked: list[RankedStory] = []
    publishers: Counter[str] = Counter()
    sections: Counter[Topic] = Counter()
    for story in ranked:
        lead = story.articles[0]
        if (
            publishers[lead.publisher] >= _MAX_PER_PUBLISHER
            or sections[lead.section] >= _MAX_PER_SECTION
        ):
            continue
        picked.append(story)
        publishers[lead.publisher] += 1
        sections[lead.section] += 1
        if len(picked) == _MAX_STORIES:
            break
    return picked


def _to_story(story: RankedStory) -> Story:
    headline, *coverage = (
        Link.model_validate(article, from_attributes=True) for article in story.articles
    )
    return Story(
        section=story.articles[0].section,
        headline=headline,
        coverage=tuple(coverage),
        image=_find_image(story.articles),
        newsroom_count=story.newsroom_count,
        discussion_url=HttpUrl(story.discussion.url) if story.discussion else None,
        discussion_points=story.discussion.points if story.discussion else 0,
    )


def _find_image(articles: Iterable[Article]) -> Image | None:
    for article in articles:
        if article.image_url:
            return Image(
                url=HttpUrl(article.image_url),
                publisher=article.publisher,
                article_url=HttpUrl(article.url),
            )
    return None

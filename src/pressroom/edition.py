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
# Keep one topic from taking over the top of the front page when other news exists.
_TOP_STORIES: Final = 10
_MAX_TOP_PER_SECTION: Final = 4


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


def with_preview(live: Live, next_press: datetime) -> Live:
    """Keep early copies in Live only. They must never satisfy the daily print check."""
    if not next_press - timedelta(hours=2) <= live.built_at < next_press:
        return live
    stories = tuple(
        story
        for story in live.stories
        if next_press - NEWS_WINDOW <= story.headline.published_at < live.built_at
    )
    if not stories:
        return live
    preview = Edition(
        date=next_press.date(),
        built_at=next_press,
        alerts=live.alerts,
        stories=stories[:_MAX_STORIES],
        projects=(),
    )
    return live.model_copy(update={"preview": preview})


def _pick(ranked: Iterable[RankedStory]) -> list[RankedStory]:
    picked: list[RankedStory] = []
    deferred: list[RankedStory] = []
    publishers: Counter[str] = Counter()
    sections: Counter[Topic] = Counter()

    def can_add(story: RankedStory, section_limit: int) -> bool:
        lead = story.articles[0]
        return (
            publishers[lead.publisher] < _MAX_PER_PUBLISHER
            and sections[lead.section] < section_limit
        )

    def add(story: RankedStory) -> None:
        lead = story.articles[0]
        picked.append(story)
        publishers[lead.publisher] += 1
        sections[lead.section] += 1

    all_ranked = list(ranked)
    # With all four desks represented, leave room for at least one from each.
    topics = {story.articles[0].section for story in all_ranked}
    limit = 3 if len(topics) >= 4 else _MAX_TOP_PER_SECTION
    for story in all_ranked:
        if len(picked) < _TOP_STORIES and can_add(story, limit):
            add(story)
        elif can_add(story, _MAX_PER_SECTION):
            deferred.append(story)

    if limit < _MAX_TOP_PER_SECTION and len(picked) < _TOP_STORIES:
        remaining = []
        for story in deferred:
            if len(picked) < _TOP_STORIES and can_add(story, _MAX_TOP_PER_SECTION):
                add(story)
            else:
                remaining.append(story)
        deferred = remaining

    for story in deferred:
        if len(picked) == _MAX_STORIES:
            break
        if can_add(story, _MAX_PER_SECTION):
            add(story)

    # Break up runs from one publisher without changing the topic mix or the lead.
    for index in range(1, len(picked)):
        previous = picked[index - 1].articles[0]
        current = picked[index].articles[0]
        if previous.publisher != current.publisher:
            continue
        for later in range(index + 1, len(picked)):
            candidate = picked[later].articles[0]
            if candidate.section == current.section and candidate.publisher != current.publisher:
                picked[index], picked[later] = picked[later], picked[index]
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


def _find_image(articles: Sequence[Article]) -> Image | None:
    # Prefer the lead publisher or an official post before secondary coverage banners.
    ordered = [
        *articles[:1],
        *(article for article in articles[1:] if article.origin is Origin.OFFICIAL),
        *(article for article in articles[1:] if article.origin is not Origin.OFFICIAL),
    ]
    for article in ordered:
        if article.image_url:
            return Image(
                url=HttpUrl(article.image_url),
                publisher=article.publisher,
                article_url=HttpUrl(article.url),
            )
    return None

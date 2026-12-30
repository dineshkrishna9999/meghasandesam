from collections import Counter
from collections.abc import Iterable, Sequence
from datetime import datetime, timedelta
from typing import Final

from pydantic import HttpUrl

from pressroom.group import group_articles
from pressroom.models import Article, Edition, Image, LeadStyle, Link, Live, Story
from pressroom.rank import RankedStory, rank_stories

NEWS_WINDOW: Final = timedelta(days=1)

_MAX_STORIES: Final = 30
_MAX_WIRE: Final = 10
_MAX_PER_SECTION: Final = 7
_MAX_PER_PUBLISHER: Final = 4
_MAX_WIRE_PER_PUBLISHER: Final = 1
_MIN_SCORE: Final = 2.7
_BANNER_NEWSROOMS: Final = 4
_STANDARD_NEWSROOMS: Final = 2


def build_edition(articles: Sequence[Article], press_time: datetime) -> Edition:
    ranked = rank_stories(group_articles(articles), press_time)
    covered = [s for s in ranked if s.newsroom_count and s.score >= _MIN_SCORE]
    # The wire holds what newsrooms missed: official posts and Hacker News finds.
    missed = [s for s in ranked if not s.newsroom_count]
    stories = _pick(covered, _MAX_STORIES, _MAX_PER_PUBLISHER, _MAX_PER_SECTION)
    if not stories:
        raise ValueError("No story is strong enough to print")
    return Edition(
        date=press_time.date(),
        built_at=press_time,
        lead_style=_lead_style(stories[0]),
        stories=tuple(map(_to_story, stories)),
        wire=tuple(map(_to_story, _pick(missed, _MAX_WIRE, _MAX_WIRE_PER_PUBLISHER, _MAX_WIRE))),
    )


def build_live(articles: Sequence[Article], now: datetime) -> Live:
    ranked = rank_stories(group_articles(articles), now)
    return Live(built_at=now, stories=tuple(map(_to_story, ranked)))


def _pick(
    ranked: Iterable[RankedStory], limit: int, per_publisher: int, per_section: int
) -> list[RankedStory]:
    picked: list[RankedStory] = []
    publishers: Counter[str] = Counter()
    sections: Counter[str] = Counter()
    for story in ranked:
        lead = story.articles[0]
        if publishers[lead.publisher] >= per_publisher or sections[lead.section] >= per_section:
            continue
        picked.append(story)
        publishers[lead.publisher] += 1
        sections[lead.section] += 1
        if len(picked) == limit:
            break
    return picked


def _lead_style(story: RankedStory) -> LeadStyle:
    if story.newsroom_count >= _BANNER_NEWSROOMS:
        return LeadStyle.BANNER
    if story.newsroom_count >= _STANDARD_NEWSROOMS:
        return LeadStyle.STANDARD
    return LeadStyle.NONE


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

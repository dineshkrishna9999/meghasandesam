from datetime import timedelta

import pytest
from conftest import NOW

from pressroom.config import PaperConfig
from pressroom.fetch import FeedEntry, HackerNewsPost
from pressroom.models import Article, Origin
from pressroom.normalize import canonical_url, clean_text, to_articles

SINCE = NOW - timedelta(hours=36)


def _entry(
    config: PaperConfig, source: str, title: str, url: str = "https://example.com/a", age: int = 1
) -> FeedEntry:
    found = next(item for item in config.sources if item.name == source)
    return FeedEntry(found, title, url, NOW - timedelta(hours=age))


def _post(title: str, url: str, points: int = 500, age: int = 1) -> HackerNewsPost:
    published_at = NOW - timedelta(hours=age)
    return HackerNewsPost(
        title, url, published_at, points, "https://news.ycombinator.com/item?id=1"
    )


def _articles(
    config: PaperConfig, *entries: FeedEntry, posts: tuple[HackerNewsPost, ...] = ()
) -> list[Article]:
    return to_articles(entries, posts, config, SINCE, NOW)


def test_canonical_url_ignores_tracking_and_www() -> None:
    assert canonical_url("https://www.a.com/x/?utm_source=rss&id=2") == canonical_url(
        "http://a.com/x?id=2"
    )


def test_clean_text_removes_markup() -> None:
    assert clean_text("<b>AT&amp;T</b>\n  hacked") == "AT&T hacked"


@pytest.mark.parametrize(
    "title",
    [
        "Best laptop deals this week",
        "Today's Wordle answer from OpenAI",
        "How to speed up Android",
        "[$] Linux kernel scheduling",
    ],
)
def test_articles_that_are_not_news_are_dropped(config: PaperConfig, title: str) -> None:
    assert _articles(config, _entry(config, "Engadget", title)) == []


def test_old_and_future_articles_are_dropped(config: PaperConfig) -> None:
    old = _entry(config, "Engadget", "Hackers breach OpenAI", age=37)
    future = _entry(config, "Engadget", "Hackers breach Google", "https://example.com/b", age=-1)
    assert _articles(config, old, future) == []


def test_old_hacker_news_posts_are_dropped(config: PaperConfig) -> None:
    post = _post("Google discloses breach", "https://blog.google/security/post", age=37)
    assert _articles(config, posts=(post,)) == []


def test_an_article_is_never_in_two_editions(config: PaperConfig) -> None:
    entry = _entry(config, "Engadget", "Hackers breach OpenAI", age=0)
    assert _articles(config, entry) == []
    assert len(to_articles([entry], [], config, NOW, NOW + timedelta(hours=1))) == 1


def test_hearing_aids_are_not_policy(config: PaperConfig) -> None:
    title = "Samsung adds hearing aid features to some Galaxy Buds models in the US"
    assert _articles(config, _entry(config, "Engadget", title)) == []


def test_discussion_joins_the_article_with_the_same_link(config: PaperConfig) -> None:
    entry = _entry(config, "Engadget", "Hackers breach OpenAI", "https://a.com/x?utm_source=rss")
    (article,) = _articles(config, entry, posts=(_post("OpenAI breached", "https://a.com/x", 41),))
    assert article.publisher == "Engadget"
    assert article.discussion and article.discussion.points == 41


def test_hacker_news_link_is_credited_to_a_known_source(config: PaperConfig) -> None:
    post = _post("Google discloses breach", "https://blog.google/security/post")
    (article,) = _articles(config, posts=(post,))
    assert (article.publisher, article.origin) == ("Google", Origin.OFFICIAL)


def test_unknown_hacker_news_link_needs_strong_interest(config: PaperConfig) -> None:
    title, url = "Linux project releases a fix", "https://small.example/post"
    assert _articles(config, posts=(_post(title, url, 299),)) == []
    (article,) = _articles(config, posts=(_post(title, url, 300),))
    assert (article.publisher, article.origin) == ("small.example", Origin.COMMUNITY)

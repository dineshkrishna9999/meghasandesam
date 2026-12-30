import html
import re
from collections.abc import Iterable
from dataclasses import replace
from datetime import datetime
from typing import Final
from urllib.parse import parse_qsl, urlencode, urlsplit

from pressroom.config import PaperConfig, Source, SourceKind
from pressroom.fetch import FeedEntry, HackerNewsPost
from pressroom.models import Article, Discussion, Origin, Topic
from pressroom.vocabulary import describes_event, find_feature_version, is_news, is_release

_SUMMARY_LENGTH: Final = 260
_TRACKING_PARAMETER: Final = re.compile(r"^(?:utm_.*|fbclid|gclid)$", re.IGNORECASE)
# A post with no newsroom article needs strong interest to be printed.
_HN_DISCOVERY_POINTS: Final = 200
_SOCIAL_HOSTS: Final = frozenset({"x.com", "twitter.com", "reddit.com", "old.reddit.com"})


def to_articles(
    entries: Iterable[FeedEntry],
    posts: Iterable[HackerNewsPost],
    config: PaperConfig,
    since: datetime,
    until: datetime,
) -> list[Article]:
    articles: dict[str, Article] = {}
    source_of = {source.site: source for source in config.sources if source.site}
    for entry in entries:
        article = _from_entry(entry, config)
        if article and since <= article.published_at < until:
            articles.setdefault(canonical_url(article.url), article)
    for post in posts:
        key = canonical_url(post.url)
        discussion = Discussion(url=post.discussion_url, points=post.points)
        if key in articles:
            articles[key] = replace(articles[key], discussion=discussion)
        elif since <= post.published_at < until:
            source = source_of.get(_host(post.url))
            if found := _from_post(post, discussion, source, config):
                articles[key] = found
    return list(articles.values())


def canonical_url(url: str) -> str:
    parts = urlsplit(url)
    query = sorted(
        (key, value)
        for key, value in parse_qsl(parts.query, keep_blank_values=True)
        if not _TRACKING_PARAMETER.match(key)
    )
    address = _host(url) + parts.path.rstrip("/")
    return f"{address}?{urlencode(query)}" if query else address


def clean_text(text: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", text)).split())


def _from_entry(entry: FeedEntry, config: PaperConfig) -> Article | None:
    source = entry.source
    is_version = source.kind is SourceKind.RELEASES
    title = clean_text(entry.title)
    if is_version:
        version = find_feature_version(title)
        if not version:
            return None
        title = f"{source.name} {version}"
    section = source.section or _find_section(config, title)
    if not section or not is_news(title):
        return None
    # A source with a fixed section is about one topic. Others also print opinions and general news.
    if not source.section and (config.ignores(title) or not describes_event(title)):
        return None
    return Article(
        title=title,
        url=entry.url,
        publisher=source.name,
        owner=source.owner or source.name,
        origin=Origin.OFFICIAL if is_version else Origin(source.kind),
        section=section,
        published_at=entry.published_at,
        summary=clean_text(entry.summary)[:_SUMMARY_LENGTH],
        # Pictures in release notes are usually small photos of contributors.
        image_url=None if is_version else entry.image_url,
    )


def _from_post(
    post: HackerNewsPost, discussion: Discussion, source: Source | None, config: PaperConfig
) -> Article | None:
    title = clean_text(post.title)
    host = _host(post.url)
    section = (source.section if source else None) or _find_section(config, title)
    if (
        not section
        or post.points < _HN_DISCOVERY_POINTS
        or host in _SOCIAL_HOSTS
        or not is_news(title)
        or not describes_event(title)
        or config.ignores(title)
    ):
        return None
    is_newsroom = source is not None and source.kind is SourceKind.NEWSROOM
    origin = Origin.NEWSROOM if is_newsroom else Origin.OFFICIAL
    return Article(
        title=title,
        url=post.url,
        publisher=source.name if source else host,
        owner=(source.owner or source.name) if source else host,
        origin=origin if source else Origin.COMMUNITY,
        section=section,
        published_at=post.published_at,
        discussion=discussion,
    )


def _find_section(config: PaperConfig, title: str) -> Topic | None:
    if is_release(title):
        return Topic.RELEASES
    return next((section.name for section in config.sections if section.matches(title)), None)


def _host(url: str) -> str:
    return (urlsplit(url).hostname or "").removeprefix("www.")

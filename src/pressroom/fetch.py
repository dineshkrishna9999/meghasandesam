import asyncio
import calendar
import html
import logging
import os
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Final

import feedparser
import httpx

from pressroom.config import Source

_LOGGER = logging.getLogger(__name__)

GITHUB_API: Final = "https://api.github.com"

_HN_SEARCH_URL: Final = "https://hn.algolia.com/api/v1/search"
_HN_ITEM_URL: Final = "https://news.ycombinator.com/item?id="
_HN_MIN_POINTS: Final = 40
_HN_MAX_POSTS: Final = 200
_MAX_CONNECTIONS: Final = 16
_TIMEOUT_SECONDS: Final = 20
_INLINE_IMAGE: Final = re.compile(r'<img[^>]+src="([^"]+)"', re.IGNORECASE)
_USER_AGENT: Final = "pressroom/0.1 (feed reader)"
# Below this share of working feeds, publisher counts are misleading.
_MIN_WORKING_SHARE: Final = 0.6


@dataclass(frozen=True, slots=True)
class FeedEntry:
    source: Source
    title: str
    url: str
    published_at: datetime
    summary: str = ""
    image_url: str | None = None


@dataclass(frozen=True, slots=True)
class HackerNewsPost:
    title: str
    url: str
    published_at: datetime
    points: int
    discussion_url: str


def create_client() -> httpx.AsyncClient:
    return httpx.AsyncClient(
        # Waiting for a free connection must not count as a slow feed.
        timeout=httpx.Timeout(_TIMEOUT_SECONDS, pool=None),
        follow_redirects=True,
        headers={"User-Agent": _USER_AGENT},
        limits=httpx.Limits(max_connections=_MAX_CONNECTIONS),
    )


async def fetch_json(
    client: httpx.AsyncClient, url: str, params: Mapping[str, str] | None = None
) -> Any:
    """Return the decoded answer, or None if the service does not work now."""
    # Without a token, GitHub limits each address, and GitHub Actions jobs share addresses.
    token = os.environ.get("GITHUB_TOKEN") if url.startswith(GITHUB_API) else None
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    try:
        response = await client.get(url, params=params, headers=headers)
        response.raise_for_status()
        return response.json()
    except (httpx.HTTPError, ValueError) as error:
        _LOGGER.warning("Skipped %s: %r", url, error)
        return None


async def fetch_all(
    client: httpx.AsyncClient, sources: Sequence[Source], since: datetime
) -> tuple[list[FeedEntry], list[HackerNewsPost]]:
    feeds, posts = await asyncio.gather(
        asyncio.gather(*(_fetch_feed(client, source) for source in sources)),
        _fetch_hacker_news(client, since),
    )
    working = sum(bool(feed) for feed in feeds)
    _LOGGER.info("%d of %d feeds returned entries", working, len(sources))
    if working < len(sources) * _MIN_WORKING_SHARE:
        raise RuntimeError(f"Only {working} of {len(sources)} feeds returned entries")
    return [entry for feed in feeds for entry in feed], posts


def parse_feed(source: Source, content: bytes) -> list[FeedEntry]:
    entries = (_parse_entry(source, item) for item in feedparser.parse(content).entries)
    return [entry for entry in entries if entry]


async def _fetch_feed(client: httpx.AsyncClient, source: Source) -> list[FeedEntry]:
    try:
        response = await client.get(str(source.url))
        response.raise_for_status()
    except httpx.HTTPError as error:
        _LOGGER.warning("Skipped %s: %r", source.name, error)
        return []
    return parse_feed(source, response.content)


async def _fetch_hacker_news(client: httpx.AsyncClient, since: datetime) -> list[HackerNewsPost]:
    params = {
        "tags": "story",
        "numericFilters": f"created_at_i>{int(since.timestamp())},points>={_HN_MIN_POINTS}",
        "hitsPerPage": str(_HN_MAX_POSTS),
    }
    found = await fetch_json(client, _HN_SEARCH_URL, params) or {"hits": []}
    return [
        HackerNewsPost(
            title=hit["title"],
            url=hit["url"],
            published_at=datetime.fromtimestamp(hit["created_at_i"], UTC),
            points=hit["points"],
            discussion_url=f"{_HN_ITEM_URL}{hit['objectID']}",
        )
        for hit in found["hits"]
        if hit.get("title") and _is_web_url(hit.get("url"))
    ]


def _parse_entry(source: Source, item: Any) -> FeedEntry | None:
    published = item.get("published_parsed") or item.get("updated_parsed")
    if not (published and item.get("title") and _is_web_url(item.get("link"))):
        return None
    return FeedEntry(
        source=source,
        title=item.title,
        url=item.link,
        published_at=datetime.fromtimestamp(calendar.timegm(published), UTC),
        summary=item.get("summary", ""),
        image_url=_find_image(item) if source.use_images else None,
    )


def _find_image(item: Any) -> str | None:
    """Return the picture that the publisher put in its own feed."""
    media = [m for m in item.get("media_content", []) if m.get("medium", "image") == "image"]
    largest_first = sorted(media, key=_width, reverse=True)
    enclosures = [e for e in item.get("enclosures", []) if e.get("type", "").startswith("image/")]
    body = "".join([item.get("summary", ""), *(part.value for part in item.get("content", []))])
    candidates = [
        *(m.get("url") for m in [*largest_first, *item.get("media_thumbnail", [])]),
        *(e.get("href") for e in enclosures),
        *_INLINE_IMAGE.findall(body),
    ]
    # Browsers block http pictures on an https page.
    return next(
        (html.unescape(url) for url in candidates if url and url.startswith("https://")), None
    )


def _width(media: Any) -> int:
    # Some feeds send values such as "100%".
    width = str(media.get("width", ""))
    return int(width) if width.isdecimal() else 0


def _is_web_url(url: str | None) -> bool:
    return bool(url) and str(url).startswith(("https://", "http://"))

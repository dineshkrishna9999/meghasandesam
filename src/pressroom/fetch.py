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
from urllib.parse import urljoin

import feedparser
import httpx
from pydantic import HttpUrl, ValidationError

from pressroom.config import Source, SourceKind
from pressroom.models import Image, Link, Origin, Story

_LOGGER = logging.getLogger(__name__)

GITHUB_API: Final = "https://api.github.com"

_HN_SEARCH_URL: Final = "https://hn.algolia.com/api/v1/search"
_HN_ITEM_URL: Final = "https://news.ycombinator.com/item?id="
_HN_MIN_POINTS: Final = 40
_HN_MAX_POSTS: Final = 200
_MAX_CONNECTIONS: Final = 16
_TIMEOUT_SECONDS: Final = 20
_IMAGE_TIMEOUT_SECONDS: Final = 8
_HEAD_BYTES: Final = 65_536
_INLINE_IMAGE: Final = re.compile(r'<img[^>]+src="([^"]+)"', re.IGNORECASE)
_META_TAG: Final = re.compile(r"<meta\b[^>]+>", re.IGNORECASE)
_META_ATTR: Final = re.compile(r"""(\w[\w:-]*)\s*=\s*(?:"([^"]*)"|'([^']*)')""")
_META_IMAGE_KEYS: Final = frozenset(
    {
        "og:image",
        "og:image:url",
        "og:image:secure_url",
        "twitter:image",
        "twitter:image:src",
    }
)
_BAD_IMAGE: Final = re.compile(
    r"(?:avatar|gravatar|favicon|pixel|tracker|spacer|1x1|feedburner|badge|emoji"
    r"|default[-_](?:og|share)|opengraph\.githubassets\.com|\.svg(?:$|\?)|\.ico(?:$|\?))",
    re.IGNORECASE,
)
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
        (
            unescaped
            for url in candidates
            if url and _is_usable_image(unescaped := html.unescape(url))
        ),
        None,
    )


async def enrich_story_images(
    client: httpx.AsyncClient, stories: Sequence[Story], sources: Sequence[Source]
) -> tuple[Story, ...]:
    """Fill missing or secondary story pictures from the lead or official article page."""
    source_by_name = {source.name: source for source in sources}
    enriched = await asyncio.gather(
        *(_enrich_story_image(client, story, source_by_name) for story in stories)
    )
    return tuple(enriched)


async def fetch_page_image(client: httpx.AsyncClient, url: str) -> str | None:
    """Read the preview picture from the top of an article page."""
    chunks: list[bytes] = []
    size = 0
    try:
        async with client.stream("GET", url, timeout=_IMAGE_TIMEOUT_SECONDS) as response:
            response.raise_for_status()
            if "html" not in response.headers.get("content-type", "").casefold():
                return None
            async for chunk in response.aiter_bytes():
                chunks.append(chunk)
                size += len(chunk)
                if b"</head>" in chunk.lower() or size >= _HEAD_BYTES:
                    break
            base_url = str(response.url)
    except httpx.HTTPError:
        return None
    markup = b"".join(chunks).decode("utf-8", errors="ignore")
    return _extract_meta_image(markup, base_url)


async def _enrich_story_image(
    client: httpx.AsyncClient, story: Story, source_by_name: Mapping[str, Source]
) -> Story:
    if story.image is not None and story.image.publisher == story.headline.publisher:
        return story
    candidates = [
        story.headline,
        *(link for link in story.coverage if link.origin is Origin.OFFICIAL),
    ]
    for link in candidates:
        if not _allows_page_image(link, source_by_name):
            continue
        found = await fetch_page_image(client, str(link.url))
        if not found:
            continue
        try:
            image = Image(url=HttpUrl(found), publisher=link.publisher, article_url=link.url)
            return story.model_copy(update={"image": image})
        except ValidationError:
            continue
    return story


def _allows_page_image(link: Link, source_by_name: Mapping[str, Source]) -> bool:
    source = source_by_name.get(link.publisher)
    if source is not None:
        return source.use_images and source.kind is not SourceKind.RELEASES
    return True


def _extract_meta_image(markup: str, base_url: str) -> str | None:
    for tag in _META_TAG.findall(markup):
        attrs = {key.casefold(): (v1 or v2) for key, v1, v2 in _META_ATTR.findall(tag)}
        key = (attrs.get("property") or attrs.get("name") or "").casefold()
        content = attrs.get("content", "").strip()
        if key in _META_IMAGE_KEYS and content:
            resolved = urljoin(base_url, html.unescape(content))
            if _is_usable_image(resolved):
                return resolved
    return None


def _is_usable_image(url: str) -> bool:
    return url.startswith("https://") and _BAD_IMAGE.search(url) is None


def _width(media: Any) -> int:
    # Some feeds send values such as "100%".
    width = str(media.get("width", ""))
    return int(width) if width.isdecimal() else 0


def _is_web_url(url: str | None) -> bool:
    return bool(url) and str(url).startswith(("https://", "http://"))

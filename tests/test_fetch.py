import asyncio
from datetime import UTC, datetime

import httpx
import pytest
from conftest import NOW

from pressroom.config import PaperConfig
from pressroom.fetch import fetch_all, parse_feed

FEED = b"""<rss version="2.0"><channel>
<item><title>Rust 2.0 released</title><link>https://example.com/rust</link>
<pubDate>Wed, 30 Dec 2026 06:00:00 GMT</pubDate></item>
<item><title>No date</title><link>https://example.com/no-date</link></item>
<item><title>Bad link</title><link>javascript:alert(1)</link>
<pubDate>Wed, 30 Dec 2026 06:00:00 GMT</pubDate></item>
</channel></rss>"""


def test_parse_feed_keeps_only_dated_entries_with_web_links(config: PaperConfig) -> None:
    (entry,) = parse_feed(config.sources[0], FEED)
    assert entry.title == "Rust 2.0 released"
    assert entry.published_at == datetime(2026, 12, 30, 6, tzinfo=UTC)


def test_one_broken_feed_does_not_stop_the_paper(config: PaperConfig) -> None:
    broken = str(config.sources[0].url)

    def respond(request: httpx.Request) -> httpx.Response:
        if request.url.host == "hn.algolia.com":
            return httpx.Response(200, json={"hits": []})
        return (
            httpx.Response(500) if str(request.url) == broken else httpx.Response(200, content=FEED)
        )

    entries, posts = asyncio.run(_fetch(config, respond))
    assert len(entries) == len(config.sources) - 1
    assert posts == []


def test_paper_is_not_printed_when_most_feeds_fail(config: PaperConfig) -> None:
    with pytest.raises(RuntimeError, match="Only 0 of"):
        asyncio.run(_fetch(config, lambda _: httpx.Response(503)))


async def _fetch(config: PaperConfig, respond):  # type: ignore[no-untyped-def]
    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        return await fetch_all(client, config.sources, NOW)

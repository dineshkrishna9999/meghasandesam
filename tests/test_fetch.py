import asyncio
from dataclasses import replace
from datetime import UTC, datetime

import httpx
import pytest
from conftest import NOW

from pressroom.config import PaperConfig
from pressroom.edition import build_edition
from pressroom.fetch import enrich_story_images, fetch_all, parse_feed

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


@pytest.mark.parametrize(
    ("markup", "expected"),
    [
        (
            '<media:content url="https://a.com/s.jpg" medium="image" width="200"/>'
            '<media:content url="https://a.com/l.jpg" medium="image" width="900"/>',
            "https://a.com/l.jpg",
        ),
        ('<enclosure url="https://a.com/e.jpg" type="image/jpeg"/>', "https://a.com/e.jpg"),
        ('<description>&lt;img src="https://a.com/i.jpg"&gt;</description>', "https://a.com/i.jpg"),
        (
            '<media:content url="https://a.com/p.jpg" medium="image" width="100%"/>',
            "https://a.com/p.jpg",
        ),
        ('<media:content url="https://a.com/v.mp4" medium="video"/>', None),
        ('<media:thumbnail url="http://a.com/insecure.jpg"/>', None),
    ],
)
def test_picture_comes_from_the_feed(
    config: PaperConfig, markup: str, expected: str | None
) -> None:
    feed = FEED.replace(
        b'version="2.0"', b'version="2.0" xmlns:media="http://search.yahoo.com/mrss/"'
    )
    source = config.sources[0]
    (entry,) = parse_feed(source, feed.replace(b"</item>", markup.encode() + b"</item>", 1))
    assert entry.image_url == expected
    silent = source.model_copy(update={"use_images": False})
    (entry,) = parse_feed(silent, feed.replace(b"</item>", markup.encode() + b"</item>", 1))
    assert entry.image_url is None


async def _fetch(config: PaperConfig, respond):  # type: ignore[no-untyped-def]
    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        return await fetch_all(client, config.sources, NOW)


def test_enrich_story_images_prefers_lead_page_preview_and_skips_avatars(
    config: PaperConfig,
    make_article,  # type: ignore[no-untyped-def]
) -> None:
    lead = replace(
        make_article("The Verge reports Claude device flaw", "The Verge"),
        url="https://theverge.com/a",
    )
    secondary = replace(
        make_article("Claude flaw", "The Hacker News"),
        url="https://thehackernews.com/a",
        image_url="https://thn.com/s.jpg",
    )
    other = make_article("The Verge reports Claude device flaw today", "Ars Technica")
    edition = build_edition([lead, secondary, other], (), (), NOW)

    def respond(request: httpx.Request) -> httpx.Response:
        html = (
            b"<html><head>"
            b'<meta property="og:image" content="https://a.com/avatar.png">'
            b'<meta content="/hero.jpg" property="og:image">'
            b"</head></html>"
        )
        return httpx.Response(200, headers={"content-type": "text/html"}, content=html)

    async def run() -> tuple:  # type: ignore[type-arg]
        async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
            return await enrich_story_images(client, edition.stories, config.sources)

    (story,) = asyncio.run(run())
    assert story.image is not None
    assert str(story.image.url) == "https://theverge.com/hero.jpg"
    assert story.image.publisher == "The Verge"

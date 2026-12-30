from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from pressroom.config import PaperConfig, load_config
from pressroom.models import Article, Origin, Topic

NOW = datetime(2026, 12, 30, 8, tzinfo=UTC)

type MakeArticle = Callable[..., Article]


@pytest.fixture(scope="session")
def config() -> PaperConfig:
    return load_config(Path(__file__).parent.parent / "paper.toml")


@pytest.fixture
def make_article() -> MakeArticle:
    def make(
        title: str,
        publisher: str = "Engadget",
        *,
        origin: Origin = Origin.NEWSROOM,
        section: Topic = Topic.FIX_NOW,
        hours_old: float = 2,
        owner: str | None = None,
        summary: str = "",
    ) -> Article:
        return Article(
            title=title,
            url=f"https://example.com/{publisher}/{title}".replace(" ", "-"),
            publisher=publisher,
            owner=owner or publisher,
            origin=origin,
            section=section,
            published_at=NOW - timedelta(hours=hours_old),
            summary=summary,
        )

    return make

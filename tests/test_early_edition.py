import asyncio
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import AsyncMock, patch

from pressroom.cli import _publish
from pressroom.config import PaperConfig
from pressroom.fetch import FeedEntry
from pressroom.models import Edition, Live


def test_early_copies_never_block_the_full_paper(config: PaperConfig, tmp_path: Path) -> None:
    press = config.last_press_time(datetime(2026, 12, 31, 1, tzinfo=UTC))
    source = next(item for item in config.sources if item.name == "The Verge")
    entries = [
        FeedEntry(source, title, f"https://example.org/{i}", press - timedelta(minutes=age))
        for i, (title, age) in enumerate(
            [
                ("OpenAI launches new model", 180),
                ("Python 3.15 released", 75),
                ("Linux fixes kernel flaw", 5),
                ("Docker adds storage support", -2),
            ]
        )
    ]
    editions = tmp_path / "editions"
    live = tmp_path / "live.json"
    final = editions / f"{press.date()}.json"

    def publish(minutes: int) -> Live:
        now = press + timedelta(minutes=minutes)
        with (
            patch("pressroom.cli.datetime") as clock,
            patch("pressroom.cli.fetch_all", return_value=(entries, [])),
            patch("pressroom.cli.fetch_alerts", return_value=()),
            patch("pressroom.cli.fetch_projects", return_value=()),
            patch("pressroom.cli.enrich_story_images", AsyncMock(side_effect=lambda _, s, c: s)),
        ):
            clock.now.return_value = now.astimezone(UTC)
            asyncio.run(_publish(Path("paper.toml"), editions, live))
        return Live.model_validate_json(live.read_bytes())

    # Start with a real previous paper, not an empty fixture.
    entries.append(
        FeedEntry(
            source, "Rust 2.0 released", "https://example.org/old", press - timedelta(hours=26)
        )
    )
    assert publish(-121).preview is None
    for minutes, count in [(-113, 1), (-53, 2)]:
        early = publish(minutes).preview
        assert early and early.date == press.date() and early.built_at == press
        assert len(early.stories) == count
        assert not final.exists()

    assert publish(0).preview is None
    content = final.read_bytes()
    assert len(Edition.model_validate_json(content).stories) == 3
    after = publish(7)
    assert after.preview is None
    assert [s.headline.title for s in after.stories] == ["Docker adds storage support"]
    assert final.read_bytes() == content

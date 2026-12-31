import argparse
import asyncio
import logging
from datetime import UTC, datetime
from pathlib import Path

from pydantic import BaseModel

from pressroom.alerts import fetch_alerts
from pressroom.config import load_config
from pressroom.edition import (
    NEWS_WINDOW,
    build_edition,
    build_live,
    find_printed,
    select_articles,
    with_preview,
)
from pressroom.fetch import create_client, enrich_story_images, fetch_all
from pressroom.models import Edition
from pressroom.normalize import to_articles
from pressroom.projects import fetch_projects

_LOGGER = logging.getLogger(__name__)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Update the live news, and print today's paper if it is missing."
    )
    parser.add_argument("--config", type=Path, default=Path("paper.toml"))
    parser.add_argument("--editions", type=Path, default=Path("editions"))
    parser.add_argument("--live", type=Path, default=Path("live.json"))
    arguments = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    asyncio.run(_publish(arguments.config, arguments.editions, arguments.live))


async def _publish(config_path: Path, editions: Path, live_path: Path) -> None:
    config = load_config(config_path)
    now = datetime.now(UTC)
    press_time = config.last_press_time(now)
    since = press_time - NEWS_WINDOW
    async with create_client() as client:
        entries, posts = await fetch_all(client, config.sources, since)
        edition_path = editions / f"{press_time.date()}.json"
        if not edition_path.exists():
            printed = find_printed(
                Edition.model_validate_json(path.read_bytes()) for path in editions.glob("*.json")
            )
            edition = build_edition(
                select_articles(entries, posts, config, press_time, printed),
                await fetch_alerts(client, since, press_time),
                await fetch_projects(client, now, printed),
                press_time,
            )
            edition = edition.model_copy(
                update={
                    "stories": await enrich_story_images(client, edition.stories, config.sources)
                }
            )
            _write(edition_path, edition)

        live = build_live(
            to_articles(entries, posts, config, press_time, now),
            await fetch_alerts(client, press_time, now),
            now,
        )
        live = live.model_copy(
            update={"stories": await enrich_story_images(client, live.stories, config.sources)}
        )
        _write(live_path, with_preview(live, press_time + NEWS_WINDOW))


def _write(path: Path, content: BaseModel) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.model_dump_json(indent=2), encoding="utf-8")
    _LOGGER.info("Wrote %s", path)


if __name__ == "__main__":
    main()

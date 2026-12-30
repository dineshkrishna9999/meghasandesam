import argparse
import asyncio
import logging
from datetime import UTC, datetime
from pathlib import Path

from pressroom.config import load_config
from pressroom.edition import NEWS_WINDOW, build_edition
from pressroom.fetch import create_client, fetch_all
from pressroom.normalize import to_articles

_LOGGER = logging.getLogger(__name__)


def main() -> None:
    parser = argparse.ArgumentParser(description="Print today's edition as JSON.")
    parser.add_argument("--config", type=Path, default=Path("paper.toml"))
    parser.add_argument("--output", type=Path, default=Path("editions"))
    arguments = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    path = asyncio.run(_print_edition(arguments.config, arguments.output))
    _LOGGER.info("Printed %s", path)


async def _print_edition(config_path: Path, output: Path) -> Path:
    config = load_config(config_path)
    now = datetime.now(UTC)
    since = now - NEWS_WINDOW
    async with create_client() as client:
        entries, posts = await fetch_all(client, config.sources, since)
    edition = build_edition(to_articles(entries, posts, config, since, now), config, now)
    output.mkdir(parents=True, exist_ok=True)
    path = output / f"{edition.date}.json"
    path.write_text(edition.model_dump_json(indent=2), encoding="utf-8")
    return path


if __name__ == "__main__":
    main()

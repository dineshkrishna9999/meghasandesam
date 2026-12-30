"""Stop a publish if the site is missing this press run's content."""

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

from pressroom.config import load_config


def web_time(value: datetime) -> str:
    return value.astimezone(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def check(now: datetime) -> None:
    config = load_config(Path("paper.toml"))
    press = config.last_press_time(now)
    date = press.date().isoformat()
    live = json.loads(Path("live.json").read_text())
    refreshed = datetime.fromisoformat(live["built_at"])
    if refreshed < press or not timedelta() <= now - refreshed < timedelta(minutes=30):
        raise SystemExit(f"Live is stale: {refreshed.isoformat()}")

    site = Path("web/dist")
    expected = {
        "index.html": f'data-press="{web_time(press)}"',
        f"{date}/index.html": f"{date}/",
        "rss.xml": f"{str(config.url).rstrip('/')}/{date}/",
        "live/index.html": f'datetime="{web_time(refreshed)}"',
    }
    for path, marker in expected.items():
        if marker not in (site / path).read_text():
            raise SystemExit(f"{path} does not contain {marker}")
    print(f"Edition {date} ready. Live refreshed at {refreshed.isoformat()}.")


if __name__ == "__main__":
    check(datetime.now(UTC))

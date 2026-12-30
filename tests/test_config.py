from datetime import UTC, datetime
from zoneinfo import ZoneInfo

import pytest
from pydantic import ValidationError

from pressroom.config import PaperConfig, Section


def test_keyword_matches_whole_words_unless_it_ends_with_a_star() -> None:
    section = Section(name="Any", keywords=("ban", "hacker*"))
    assert section.matches("Judges ban the app")
    assert section.matches("HACKERS stole code")
    assert not section.matches("Urban banana prices")


def test_source_must_use_a_known_section() -> None:
    with pytest.raises(ValidationError, match="unknown section 'Sport'"):
        PaperConfig.model_validate(
            {
                "name": "Paper",
                "tagline": "News",
                "description": "All the news",
                "url": "https://paper.example",
                "repository": "https://code.example",
                "timezone": "Asia/Kolkata",
                "press_hour": 6,
                "sections": [{"name": "AI", "keywords": ["ai"]}],
                "sources": [
                    {
                        "name": "A",
                        "url": "https://a.example/feed",
                        "kind": "newsroom",
                        "section": "Sport",
                    }
                ],
            }
        )


@pytest.mark.parametrize(
    ("now", "paper"),
    [
        (datetime(2026, 12, 31, 0, 29, tzinfo=UTC), "2026-12-30T06:00:00+05:30"),
        (datetime(2026, 12, 31, 0, 30, tzinfo=UTC), "2026-12-31T06:00:00+05:30"),
        (datetime(2026, 12, 31, 20, 0, tzinfo=UTC), "2026-12-31T06:00:00+05:30"),
    ],
)
def test_paper_is_due_at_the_local_press_hour(
    config: PaperConfig, now: datetime, paper: str
) -> None:
    india = config.model_copy(update={"timezone": ZoneInfo("Asia/Kolkata"), "press_hour": 6})
    assert india.last_press_time(now).isoformat() == paper

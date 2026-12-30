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

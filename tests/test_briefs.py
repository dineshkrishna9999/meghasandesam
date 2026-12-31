from typing import Any

import pytest

from pressroom.briefs import extract

URL = "https://example.org/releases/1"
TEXT = (
    "The release adds a command to print the configuration. It works without a network connection."
)


def response(text: str = TEXT, source: str = URL) -> dict[str, Any]:
    return {
        "status": "completed",
        "steps": [
            {
                "type": "model_output",
                "content": [
                    {
                        "type": "text",
                        "text": text,
                        "annotations": [{"type": "url_citation", "url": source}],
                    }
                ],
            }
        ],
    }


def test_only_complete_briefs_with_the_requested_source_are_accepted() -> None:
    assert extract(response(), URL) == TEXT
    assert extract(response(source="https://elsewhere.example/"), URL) is None
    assert extract({**response(), "status": "failed"}, URL) is None
    data = response()
    data["steps"][0]["content"][0].pop("annotations")
    assert extract(data, URL) is None


@pytest.mark.parametrize("text", ["SKIP", "x" * 801, TEXT + "<a>link</a>", TEXT + " https://x.com"])
def test_unsafe_or_unusable_output_is_not_displayed(text: str) -> None:
    assert extract(response(text), URL) is None

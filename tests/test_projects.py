from datetime import timedelta
from typing import Any

import pytest
from conftest import NOW

from pressroom.projects import _first_new, _from_model, _from_repository

SINCE = NOW - timedelta(days=7)


def _model(name: str = "lab/model", *tags: str, likes: int = 500, age: int = 1) -> dict[str, Any]:
    created = (NOW - timedelta(days=age)).isoformat()
    return {
        "id": name,
        "tags": tags,
        "createdAt": created,
        "pipeline_tag": "text-generation",
        "likes": likes,
    }


def test_new_model_is_described_by_its_task() -> None:
    project = _from_model(_model(), SINCE)
    assert project and project.about == "Writes text and code"


@pytest.mark.parametrize(
    "model",
    [
        _model("lab/model-GGUF"),
        _model("lab/model-Uncensored"),
        _model("lab/small", "base_model:quantized:lab/model"),
        _model(age=8),
        _model(likes=10),
    ],
)
def test_copies_and_old_models_are_dropped(model: dict[str, Any]) -> None:
    assert _from_model(model, SINCE) is None


def test_project_is_printed_only_once() -> None:
    project = _from_repository(
        {
            "full_name": "a/b",
            "description": "A tool",
            "language": "Rust",
            "html_url": "https://github.com/a/b",
            "stargazers_count": 900,
        }
    )
    assert _first_new([project], set()) == [project]
    assert _first_new([project], {"https://github.com/a/b"}) == []

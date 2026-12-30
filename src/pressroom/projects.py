"""Finds new repositories and AI models that many people like."""

import asyncio
import re
from collections.abc import Iterable, Set
from datetime import datetime, timedelta
from typing import Any, Final

import httpx
from pydantic import HttpUrl

from pressroom.fetch import GITHUB_API, fetch_json
from pressroom.models import Project, ProjectKind

_REPOSITORIES_URL: Final = f"{GITHUB_API}/search/repositories"
_MODELS_URL: Final = "https://huggingface.co/api/models"
_MODEL_PAGE: Final = "https://huggingface.co/"
_NEW: Final = timedelta(days=7)
_MIN_STARS: Final = 500
_MIN_MODEL_LIKES: Final = 200
_MAX_OF_EACH_KIND: Final = 6
# These are new packaging of an old model, not a new model.
_COPIED_MODEL: Final = re.compile(r"gguf|uncensored|abliterated|-(?:bf16|fp8|awq|int[48])$", re.I)
_QUANTIZED_TAG: Final = "base_model:quantized:"
_TASKS: Final = {
    "text-generation": "Writes text and code",
    "image-text-to-text": "Reads pictures and text, and writes text",
    "any-to-any": "Works with text, pictures and sound",
    "text-to-image": "Makes pictures from text",
    "image-to-image": "Changes pictures",
    "text-to-video": "Makes video from text",
    "image-to-video": "Makes video from a picture",
    "text-to-speech": "Reads text aloud",
    "automatic-speech-recognition": "Turns speech into text",
    "audio-to-audio": "Changes or separates sound",
    "feature-extraction": "Turns text into vectors for search",
}


async def fetch_projects(
    client: httpx.AsyncClient, now: datetime, printed: Set[str]
) -> tuple[Project, ...]:
    """Return new projects. Each project is printed once, so skip the ones in `printed`."""
    since = now - _NEW
    repositories, models = await asyncio.gather(
        fetch_json(
            client,
            _REPOSITORIES_URL,
            {
                "q": f"created:>{since.date()} stars:>={_MIN_STARS}",
                "sort": "stars",
                "per_page": "50",
            },
        ),
        fetch_json(client, _MODELS_URL, {"sort": "trendingScore", "limit": "100", "full": "true"}),
    )
    found = [
        *_first_new(map(_from_repository, (repositories or {"items": []})["items"]), printed),
        *_first_new((_from_model(item, since) for item in models or []), printed),
    ]
    return tuple(found)


def _first_new(projects: Iterable[Project | None], printed: Set[str]) -> list[Project]:
    new = [project for project in projects if project and str(project.url) not in printed]
    return new[:_MAX_OF_EACH_KIND]


def _from_repository(item: Any) -> Project | None:
    if not item["description"]:
        return None
    language = f"{item['language']}: " if item["language"] else ""
    return Project(
        kind=ProjectKind.REPOSITORY,
        name=item["full_name"],
        about=language + item["description"],
        url=HttpUrl(item["html_url"]),
        likes=item["stargazers_count"],
    )


def _from_model(item: Any, since: datetime) -> Project | None:
    is_copy = _COPIED_MODEL.search(item["id"]) or any(
        tag.startswith(_QUANTIZED_TAG) for tag in item["tags"]
    )
    is_new = datetime.fromisoformat(item["createdAt"]) >= since
    task = item.get("pipeline_tag")
    if is_copy or not is_new or not task or item["likes"] < _MIN_MODEL_LIKES:
        return None
    return Project(
        kind=ProjectKind.MODEL,
        name=item["id"],
        about=_TASKS.get(task, task.replace("-", " ").capitalize()),
        url=HttpUrl(_MODEL_PAGE + item["id"]),
        likes=item["likes"],
    )

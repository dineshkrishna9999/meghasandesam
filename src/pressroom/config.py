import re
import tomllib
from datetime import datetime, timedelta
from enum import StrEnum
from functools import cached_property
from pathlib import Path
from typing import Self
from zoneinfo import ZoneInfo

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, model_validator


class SourceKind(StrEnum):
    NEWSROOM = "newsroom"
    OFFICIAL = "official"


class _Settings(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Source(_Settings):
    name: str
    url: HttpUrl
    kind: SourceKind
    site: str | None = None
    section: str | None = None
    owner: str | None = None
    use_images: bool = True


class Section(_Settings):
    name: str
    keywords: tuple[str, ...] = Field(min_length=1)

    @cached_property
    def _pattern(self) -> re.Pattern[str]:
        return re.compile("|".join(map(_keyword_pattern, self.keywords)), re.IGNORECASE)

    def matches(self, text: str) -> bool:
        return self._pattern.search(text) is not None


class PaperConfig(_Settings):
    name: str
    tagline: str
    description: str
    native_name: str | None = None
    name_meaning: str | None = None
    url: HttpUrl
    repository: HttpUrl
    timezone: ZoneInfo
    press_hour: int = Field(ge=0, le=23)
    sections: tuple[Section, ...] = Field(min_length=1)
    sources: tuple[Source, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def _check_names(self) -> Self:
        sections = [section.name for section in self.sections]
        sources = [source.name for source in self.sources]
        for label, names in (("section", sections), ("source", sources)):
            if len(set(names)) != len(names):
                raise ValueError(f"Each {label} name must be unique")
        for source in self.sources:
            if source.section and source.section not in sections:
                raise ValueError(f"{source.name} uses unknown section {source.section!r}")
        return self

    def last_press_time(self, now: datetime) -> datetime:
        """Return the most recent time that a paper was due."""
        local = now.astimezone(self.timezone)
        today = local.replace(hour=self.press_hour, minute=0, second=0, microsecond=0)
        return today if local >= today else today - timedelta(days=1)


def load_config(path: Path) -> PaperConfig:
    with path.open("rb") as file:
        return PaperConfig.model_validate(tomllib.load(file))


def _keyword_pattern(keyword: str) -> str:
    ending = r"\w*" if keyword.endswith("*") else r"\b"
    return rf"\b{re.escape(keyword.removesuffix('*'))}{ending}"

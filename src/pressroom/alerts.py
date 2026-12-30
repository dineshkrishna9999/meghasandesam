"""Finds security problems in packages that many people use."""

import asyncio
import re
from collections import Counter, defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import datetime
from itertools import batched
from typing import Any, Final

import httpx
from pydantic import HttpUrl

from pressroom.fetch import GITHUB_API, fetch_json
from pressroom.models import Alert, Severity

_ADVISORIES_URL: Final = f"{GITHUB_API}/advisories"
_EXPLOITED_URL: Final = (
    "https://raw.githubusercontent.com/cisagov/kev-data/main/known_exploited_vulnerabilities.json"
)
_NPM_DOWNLOADS_URL: Final = "https://api.npmjs.org/downloads/point/last-week/"
_NPM_NAMES_PER_REQUEST: Final = 100
_PYPI_DOWNLOADS_URL: Final = "https://pypistats.org/api/packages/"
_MALWARE: Final = "malware"
_NPM: Final = "npm"
_PIP: Final = "pip"
_ECOSYSTEM_NAMES: Final = {
    _NPM: "npm",
    _PIP: "Python",
    "maven": "Java",
    "go": "Go",
    "rust": "Rust",
    "nuget": ".NET",
    "composer": "PHP",
    "rubygems": "Ruby",
    "actions": "GitHub Actions",
}
_MIN_WEEKLY_DOWNLOADS: Final = 1_000_000
_SEVERITIES: Final = tuple(Severity)
# Without a download count, only the severity shows what is important, so it must be higher.
_MIN_SEVERITY: Final = Severity.MEDIUM
_MIN_SEVERITY_WITHOUT_COUNT: Final = Severity.CRITICAL
_MAX_ALERTS: Final = 8


@dataclass(frozen=True, slots=True)
class _Problem:
    package: str
    ecosystem: str
    severity: Severity
    summary: str
    url: str
    fixed_in: str | None
    is_malware: bool
    is_exploited: bool


async def fetch_alerts(
    client: httpx.AsyncClient, since: datetime, until: datetime
) -> tuple[Alert, ...]:
    exploited = await _fetch_exploited(client, since)
    published = f"{since.isoformat(timespec='seconds')}..{until.isoformat(timespec='seconds')}"
    answers = await asyncio.gather(
        *(
            fetch_json(
                client, _ADVISORIES_URL, {"type": kind, "published": published, "per_page": "100"}
            )
            for kind in ("reviewed", _MALWARE)
        ),
        # An old problem is news again when attackers start to use it.
        *(fetch_json(client, _ADVISORIES_URL, {"cve_id": cve}) for cve in exploited),
    )
    advisories = {item["ghsa_id"]: item for answer in answers for item in answer or []}
    problems = [
        problem for item in advisories.values() for problem in parse_advisory(item, exploited)
    ]
    downloads = await _fetch_downloads(client, {(p.ecosystem, p.package) for p in problems})
    return build_alerts(problems, downloads)


def parse_advisory(advisory: Any, exploited: Iterable[str] = ()) -> list[_Problem]:
    """Return one problem for each package that the advisory names."""
    if advisory["severity"] not in _SEVERITIES or advisory.get("withdrawn_at"):
        return []
    fixes: defaultdict[tuple[str, str], list[str]] = defaultdict(list)
    for item in advisory["vulnerabilities"]:
        package = item["package"]
        found = fixes[package["ecosystem"], package["name"]]
        if item["first_patched_version"]:
            found.append(item["first_patched_version"])
    return [
        _Problem(
            package=name,
            ecosystem=ecosystem,
            severity=Severity(advisory["severity"]),
            summary=advisory["summary"],
            url=advisory["html_url"],
            fixed_in=max(versions, key=_version_key, default=None),
            is_malware=advisory["type"] == _MALWARE,
            is_exploited=advisory["cve_id"] in exploited,
        )
        for (ecosystem, name), versions in fixes.items()
    ]


def build_alerts(
    problems: Iterable[_Problem], downloads: dict[tuple[str, str], int]
) -> tuple[Alert, ...]:
    by_package: defaultdict[tuple[str, str], list[_Problem]] = defaultdict(list)
    for problem in problems:
        by_package[problem.ecosystem, problem.package].append(problem)
    alerts = [_to_alert(found, downloads.get(key)) for key, found in by_package.items()]
    # One advisory can name many small packages of the same project. One line is enough.
    chosen: dict[HttpUrl, Alert] = {}
    for alert in sorted(filter(_is_important, alerts), key=_importance, reverse=True):
        chosen.setdefault(alert.url, alert)
    # Give each ecosystem a turn within the same risk tier, never ahead of higher risk.
    seen: Counter[tuple[bool, bool, int, str]] = Counter()
    ordered = []
    for item in chosen.values():
        tier = _importance(item)[:3]
        key = (*tier, item.ecosystem)
        ordered.append((tier, -seen[key], item))
        seen[key] += 1
    ordered.sort(key=lambda row: (row[0], row[1]), reverse=True)
    return tuple(row[2] for row in ordered[:_MAX_ALERTS])


def _to_alert(problems: Sequence[_Problem], weekly_downloads: int | None) -> Alert:
    worst = max(problems, key=lambda p: (p.is_exploited, _SEVERITIES.index(p.severity)))
    fixes = [problem.fixed_in for problem in problems]
    # The newest fix solves every problem, but only if every problem has a fix.
    fixed_in = None if None in fixes else max((f for f in fixes if f), key=_version_key)
    return Alert(
        package=worst.package,
        ecosystem=_ECOSYSTEM_NAMES.get(worst.ecosystem, worst.ecosystem),
        severity=worst.severity,
        summary=worst.summary,
        url=HttpUrl(worst.url),
        fixed_in=fixed_in,
        weekly_downloads=weekly_downloads,
        is_malware=any(problem.is_malware for problem in problems),
        is_exploited=worst.is_exploited,
    )


def _is_important(alert: Alert) -> bool:
    if alert.is_exploited:
        return True
    severity = _SEVERITIES.index(alert.severity)
    if alert.weekly_downloads is None:
        return severity >= _SEVERITIES.index(_MIN_SEVERITY_WITHOUT_COUNT) and not alert.is_malware
    return (
        severity >= _SEVERITIES.index(_MIN_SEVERITY)
        and alert.weekly_downloads >= _MIN_WEEKLY_DOWNLOADS
    )


def _importance(alert: Alert) -> tuple[bool, bool, int, int]:
    severity = _SEVERITIES.index(alert.severity)
    downloads = alert.weekly_downloads or 0
    return alert.is_exploited, alert.is_malware, severity, downloads


def _version_key(version: str) -> list[int]:
    return [int(number) for number in re.findall(r"\d+", version)]


async def _fetch_exploited(client: httpx.AsyncClient, since: datetime) -> set[str]:
    """Return problems that the US government agency CISA saw in real attacks."""
    catalogue = await fetch_json(client, _EXPLOITED_URL) or {"vulnerabilities": []}
    first_day = since.date().isoformat()
    return {v["cveID"] for v in catalogue["vulnerabilities"] if v["dateAdded"] >= first_day}


async def _fetch_downloads(
    client: httpx.AsyncClient, packages: Iterable[tuple[str, str]]
) -> dict[tuple[str, str], int]:
    """Return weekly downloads. A package without a known count is left out."""
    npm = sorted(name for ecosystem, name in packages if ecosystem == _NPM)
    python = sorted(name for ecosystem, name in packages if ecosystem == _PIP)
    downloads: dict[tuple[str, str], int] = {}
    # npm accepts many names in one request, but not names such as "@scope/name".
    plain = [name for name in npm if not name.startswith("@")]
    for names in batched(plain, _NPM_NAMES_PER_REQUEST):
        # With two or more names, npm returns one answer for each name.
        answer = await fetch_json(client, _NPM_DOWNLOADS_URL + ",".join([*names, _NPM]))
        for name in names:
            if answer and answer.get(name):
                downloads[_NPM, name] = answer[name]["downloads"]
    # One request at a time, because both services block fast clients.
    for name in npm:
        if name.startswith("@") and (answer := await fetch_json(client, _NPM_DOWNLOADS_URL + name)):
            downloads[_NPM, name] = answer["downloads"]
    for name in python:
        url = f"{_PYPI_DOWNLOADS_URL}{name.lower()}/recent"
        if answer := await fetch_json(client, url):
            downloads[_PIP, name] = answer["data"]["last_week"]
    return downloads

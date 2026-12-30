from typing import Any

from pressroom.alerts import build_alerts, parse_advisory
from pressroom.models import Severity

POPULAR = 5_000_000


def _advisory(
    name: str = "forge",
    *fixes: str | None,
    severity: str = "high",
    ecosystem: str = "npm",
    kind: str = "reviewed",
    number: int = 1,
) -> dict[str, Any]:
    return {
        "ghsa_id": f"GHSA-{number}",
        "cve_id": f"CVE-{number}",
        "type": kind,
        "severity": severity,
        "summary": "A problem",
        "html_url": f"https://github.com/advisories/GHSA-{number}",
        "withdrawn_at": None,
        "vulnerabilities": [
            {"package": {"ecosystem": ecosystem, "name": name}, "first_patched_version": fix}
            for fix in fixes
        ],
    }


def test_alert_names_the_version_that_fixes_every_problem() -> None:
    problems = [
        *parse_advisory(_advisory("forge", "1.4.9", "1.4.10", number=1)),
        *parse_advisory(_advisory("forge", "1.5.0", severity="critical", number=2)),
    ]
    (alert,) = build_alerts(problems, {("npm", "forge"): POPULAR})
    assert (alert.fixed_in, alert.severity) == ("1.5.0", Severity.CRITICAL)


def test_no_version_is_safe_while_one_problem_has_no_fix() -> None:
    problems = [
        *parse_advisory(_advisory("forge", "1.5.0", number=1)),
        *parse_advisory(_advisory("forge", None, number=2)),
    ]
    (alert,) = build_alerts(problems, {("npm", "forge"): POPULAR})
    assert alert.fixed_in is None


def test_packages_that_few_people_use_are_left_out() -> None:
    assert build_alerts(parse_advisory(_advisory("tiny", "2.0")), {("npm", "tiny"): 900}) == ()


def test_exploited_problem_is_first_even_in_a_small_package() -> None:
    problems = [
        *parse_advisory(_advisory("forge", "1.5.0", severity="critical", number=1)),
        *parse_advisory(_advisory("tiny", "2.0", number=2), exploited={"CVE-2"}),
    ]
    alerts = build_alerts(problems, {("npm", "forge"): POPULAR, ("npm", "tiny"): 900})
    assert [alert.package for alert in alerts] == ["tiny", "forge"]


def test_without_a_download_count_only_critical_problems_are_shown() -> None:
    problems = [
        *parse_advisory(_advisory("a:b", "2.0", ecosystem="maven", severity="critical", number=1)),
        *parse_advisory(_advisory("c:d", "2.0", ecosystem="maven", severity="high", number=2)),
        *parse_advisory(_advisory("unknown", "1.0", kind="malware", severity="critical", number=3)),
    ]
    assert [alert.package for alert in build_alerts(problems, {})] == ["a:b"]


def test_popular_npm_packages_do_not_bury_other_ecosystems() -> None:
    problems = [parse_advisory(_advisory(f"lib{i}", "2.0", number=i))[0] for i in range(8)]
    problems.extend(parse_advisory(_advisory("py", "3", ecosystem="pip", number=8)))
    problems.extend(
        parse_advisory(_advisory("j:core", "2", ecosystem="maven", severity="critical", number=9))
    )
    downloads = {("npm", f"lib{i}"): POPULAR + i for i in range(8)}
    downloads["pip", "py"] = 1_500_000
    alerts = build_alerts(problems, downloads)
    assert len(alerts) == 8
    assert [alert.package for alert in alerts[:4]] == ["j:core", "lib7", "py", "lib6"]

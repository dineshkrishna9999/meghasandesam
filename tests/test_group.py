from conftest import MakeArticle

from pressroom.group import group_articles
from pressroom.models import Origin


def test_same_event_joins_and_different_events_stay_apart(make_article: MakeArticle) -> None:
    theft = [
        make_article(
            "Google says a hacker stole code from two of its Gemini AI models", "Engadget"
        ),
        make_article("Google Says Attacker Stole Code From Two Gemini A.I. Models", "NYT"),
        make_article("Google confirms hackers stole Gemini 4 AI model code in breach", "Bleeping"),
    ]
    galaxy = [
        make_article("Red Hat takes Ansible Galaxy offline following security breach", "Bleeping"),
        make_article("Red Hat Investigating Ansible Galaxy Hack", "SecurityWeek"),
    ]
    papercut = [make_article("PaperCut patches seven flaws exploited in zero-day attacks", "BBC")]

    groups = group_articles([*theft, *galaxy, *papercut])

    assert {frozenset(group) for group in groups} == {
        frozenset(theft),
        frozenset(galaxy),
        frozenset(papercut),
    }


def test_newsroom_leads_even_when_an_official_post_matches(make_article: MakeArticle) -> None:
    official = make_article(
        "Ansible Galaxy security breach", "Red Hat", origin=Origin.OFFICIAL, hours_old=1
    )
    newsroom = make_article("Red Hat confirms Ansible Galaxy security breach", "Engadget")
    (group,) = group_articles([official, newsroom])
    assert group == [newsroom, official]


def test_no_articles_make_no_groups() -> None:
    assert group_articles([]) == []

from collections import Counter
from dataclasses import replace

import pytest
from conftest import NOW, MakeArticle

from pressroom.edition import build_edition, build_live
from pressroom.models import Discussion, LeadStyle, Origin
from pressroom.rank import count_newsrooms, rank_stories

PUBLISHERS = ("Engadget", "BBC", "CNBC", "The Verge")


def test_shared_owners_and_agency_copies_count_once(make_article: MakeArticle) -> None:
    same_owner = [
        make_article("OpenAI breached", "Wired", owner="Condé Nast"),
        make_article("Hackers hit OpenAI", "Ars Technica", owner="Condé Nast"),
    ]
    agency_copies = [make_article("OpenAI breached", name) for name in PUBLISHERS]
    assert count_newsrooms(same_owner) == 1
    assert count_newsrooms(agency_copies) == 1


def test_points_only_decide_between_equal_stories(make_article: MakeArticle) -> None:
    quiet = make_article("Apple launches a phone", "BBC")
    popular = replace(
        make_article("Sony launches a phone", "CNBC"), discussion=Discussion("https://a.com", 5000)
    )
    confirmed = [make_article(f"Tesla recall {name}", name) for name in PUBLISHERS[:2]]
    ranked = rank_stories([[quiet], [popular], confirmed], NOW)
    assert [story.articles[0] for story in ranked] == [confirmed[0], popular, quiet]


@pytest.mark.parametrize(
    ("newsrooms", "style"),
    [(1, LeadStyle.NONE), (2, LeadStyle.STANDARD), (4, LeadStyle.BANNER)],
)
def test_lead_size_follows_the_number_of_newsrooms(
    make_article: MakeArticle, newsrooms: int, style: LeadStyle
) -> None:
    articles = [
        make_article(f"Google confirms Gemini code breach, {name} reports", name)
        for name in PUBLISHERS[:newsrooms]
    ]
    assert build_edition(articles, NOW).lead_style is style


def test_stories_newsrooms_missed_go_to_the_wire(make_article: MakeArticle) -> None:
    official = make_article(
        "Rust 2.0 released", "Rust", origin=Origin.OFFICIAL, section="Developers"
    )
    edition = build_edition([make_article("Hackers breach OpenAI"), official], NOW)
    assert [story.headline.publisher for story in edition.stories] == ["Engadget"]
    assert [story.headline.publisher for story in edition.wire] == ["Rust"]


def test_one_publisher_cannot_fill_the_page(make_article: MakeArticle) -> None:
    subjects = ("Oracle", "Citrix", "Adobe", "Zoom", "Slack", "Dell")
    articles = [make_article(f"{subject} discloses outage", hours_old=1) for subject in subjects]
    edition = build_edition(articles, NOW)
    publishers = Counter(story.headline.publisher for story in edition.stories)
    assert publishers == {"Engadget": 4}


def test_summaries_are_never_published(make_article: MakeArticle) -> None:
    article = make_article("Hackers breach OpenAI", summary="Text owned by the publisher")
    assert "owned by the publisher" not in build_edition([article], NOW).model_dump_json()


def test_picture_is_credited_to_the_article_that_supplied_it(make_article: MakeArticle) -> None:
    lead = make_article("Google confirms Gemini code breach", "BBC")
    other = replace(
        make_article("Google confirms Gemini code breach today", "CNBC"),
        image_url="https://cnbc.example/g.jpg",
    )
    (story,) = build_edition([lead, other], NOW).stories
    assert story.image and story.image.publisher == "CNBC"
    assert str(story.image.article_url) == other.url


def test_live_keeps_every_story(make_article: MakeArticle) -> None:
    subjects = ("Oracle", "Citrix", "Adobe", "Zoom", "Slack", "Dell")
    articles = [make_article(f"{subject} discloses outage", hours_old=1) for subject in subjects]
    assert len(build_live(articles, NOW).stories) == len(subjects)
    assert build_live([], NOW).stories == ()


def test_an_empty_paper_is_not_printed() -> None:
    with pytest.raises(ValueError, match="No story"):
        build_edition([], NOW)

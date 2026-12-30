from collections import Counter
from dataclasses import replace
from datetime import timedelta

import pytest
from conftest import NOW, MakeArticle

from pressroom.config import PaperConfig
from pressroom.edition import build_edition, build_live, find_printed, select_articles
from pressroom.fetch import FeedEntry
from pressroom.models import Discussion, Origin, Topic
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


def test_developer_interest_moves_a_story_up(make_article: MakeArticle) -> None:
    quiet = make_article("Bun launches a debugger", "The Verge")
    popular = replace(
        make_article("Deno launches a debugger", "TechCrunch"),
        discussion=Discussion("https://a.com", 1000),
    )
    ranked = rank_stories([[quiet], [popular]], NOW)
    assert [story.articles[0] for story in ranked] == [popular, quiet]


def test_one_publisher_cannot_fill_the_page(make_article: MakeArticle) -> None:
    subjects = ("Oracle", "Citrix", "Adobe", "Zoom", "Slack", "Dell")
    articles = [make_article(f"{subject} discloses outage", hours_old=1) for subject in subjects]
    edition = build_edition(articles, (), (), NOW)
    publishers = Counter(story.headline.publisher for story in edition.stories)
    assert publishers == {"Engadget": 3}


def test_repeated_publisher_yields_to_another_in_the_same_topic(make_article: MakeArticle) -> None:
    stories = [
        replace(
            make_article(title, publisher, section=Topic.RELEASES),
            discussion=Discussion(f"https://hn.example/{points}", points),
        )
        for title, publisher, points in (
            ("Rust compiler released", "BBC", 900),
            ("Linux adds network support", "BBC", 500),
            ("Kubernetes updates scheduler", "CNBC", 10),
        )
    ]
    edition = build_edition(stories, (), (), NOW)
    assert [story.headline.publisher for story in edition.stories] == ["BBC", "CNBC", "BBC"]
    assert edition.stories[0].headline.title == stories[0].title


def test_summaries_are_never_published(make_article: MakeArticle) -> None:
    article = make_article("Hackers breach OpenAI", summary="Text owned by the publisher")
    assert "owned by the publisher" not in build_edition([article], (), (), NOW).model_dump_json()


def test_picture_is_credited_to_the_article_that_supplied_it(make_article: MakeArticle) -> None:
    lead = make_article("Google confirms Gemini code breach", "BBC")
    other = replace(
        make_article("Google confirms Gemini code breach today", "CNBC"),
        image_url="https://cnbc.example/g.jpg",
    )
    (story,) = build_edition([lead, other], (), (), NOW).stories
    assert story.image and story.image.publisher == "CNBC"
    assert str(story.image.article_url) == other.url


def test_official_picture_beats_secondary_newsroom_banner(make_article: MakeArticle) -> None:
    lead = make_article("Google confirms Gemini code breach details", "BBC")
    banner = replace(
        make_article("Google confirms Gemini code breach", "The Hacker News"),
        image_url="https://thn.example/banner.jpg",
    )
    official = replace(
        make_article("Gemini code breach details", "Google"),
        origin=Origin.OFFICIAL,
        image_url="https://google.example/diagram.png",
    )
    (story,) = build_edition([lead, banner, official], (), (), NOW).stories
    assert story.headline.publisher == "BBC"
    assert story.image and story.image.publisher == "Google"


def test_top_ten_leaves_room_for_more_than_two_topics(make_article: MakeArticle) -> None:
    security_titles = (
        "Cisco fixes router vulnerability",
        "Citrix discloses cloud breach",
        "SonicWall patches gateway zero-day",
        "PaperCut closes printing exploit",
        "Apache updates broker authentication",
        "QEMU mitigates hypervisor escape",
    )
    ai_titles = (
        "OpenAI launches terminal assistant",
        "Anthropic updates desktop sandbox",
        "Mistral releases open weights",
        "DeepMind introduces theorem prover",
        "Cohere unveils retrieval benchmark",
    )
    release_titles = ("Rust 2.0 released", "Deno 3.0 available", "Postgres 19.0 ships")
    security = [
        replace(
            make_article(title, f"Sec{i}", section=Topic.FIX_NOW),
            discussion=Discussion(f"https://hn.example/{i}", 900 - i * 10),
        )
        for i, title in enumerate(security_titles)
    ]
    ai = [
        replace(
            make_article(title, f"AI{i}", section=Topic.AI),
            discussion=Discussion(f"https://hn.example/a{i}", 700 - i * 10),
        )
        for i, title in enumerate(ai_titles)
    ]
    releases = [
        make_article(title, f"Rel{i}", section=Topic.RELEASES)
        for i, title in enumerate(release_titles)
    ]
    edition = build_edition([*security, *ai, *releases], (), (), NOW)
    top_ten_topics = Counter(story.section for story in edition.stories[:10])
    assert top_ten_topics[Topic.FIX_NOW] == 4
    assert top_ten_topics[Topic.AI] == 4
    assert top_ten_topics[Topic.RELEASES] == 2
    assert Counter(story.section for story in edition.stories)[Topic.FIX_NOW] == 6

    engineering = make_article("Inside a distributed database", "Lab", section=Topic.ARCHITECTURE)
    balanced = build_edition([*security, *ai, *releases, engineering], (), (), NOW)
    assert Counter(story.section for story in balanced.stories[:10]) == {
        Topic.FIX_NOW: 3,
        Topic.AI: 3,
        Topic.RELEASES: 3,
        Topic.ARCHITECTURE: 1,
    }
    assert balanced.stories[0] == edition.stories[0]
    assert len(balanced.stories) == len(edition.stories) + 1


def test_live_keeps_every_story(make_article: MakeArticle) -> None:
    subjects = ("Oracle", "Citrix", "Adobe", "Zoom", "Slack", "Dell")
    articles = [make_article(f"{subject} discloses outage", hours_old=1) for subject in subjects]
    assert len(build_live(articles, (), NOW).stories) == len(subjects)
    assert build_live([], (), NOW).stories == ()


def test_an_empty_paper_is_not_printed() -> None:
    with pytest.raises(ValueError, match="no stories"):
        build_edition([], (), (), NOW)


def test_engineering_posts_stay_useful_until_they_are_printed(config: PaperConfig) -> None:
    def entry(name: str) -> FeedEntry:
        source = next(source for source in config.sources if source.name == name)
        url = f"https://example.com/{name}"
        return FeedEntry(source, "Rust launches a scheduler", url, NOW - timedelta(days=3))

    entries = [entry("Netflix"), entry("Rust")]
    articles = select_articles(entries, [], config, NOW, set())
    assert [article.publisher for article in articles] == ["Netflix"]
    printed = find_printed([build_edition(articles, (), (), NOW)])
    assert select_articles(entries, [], config, NOW, printed) == []

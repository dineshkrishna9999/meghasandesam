"""Joins articles about the same event, using word overlap only."""

import re
from collections.abc import Sequence
from typing import Any, Final

from sklearn.feature_extraction.text import TfidfVectorizer

from pressroom.models import Article, Origin

type Similarity = list[list[float]]

# These limits come from hand-checked front pages. Check real pages again after a change.
_MERGE: Final = 0.24
_MERGE_WITHOUT_SHARED_NAME: Final = 0.46
_MERGE_SAME_PUBLISHER: Final = 0.60
_SAME_EVENT_BONUS: Final = 0.14
# One article must be at least this close to all others. This stops chains of weak matches.
_MIN_TO_CENTRE: Final = 0.15
_TITLE_WEIGHT: Final = 3

_EVENT_WORDS: Final = frozenset(
    "breach theft testimony collection chief leak outage lawsuit bug investigation privacy".split()
)
_COMMON_CAPITALISED: Final = frozenset(
    "security the hackers hacker breach zero-day patches how what from after new for and with data "
    "code two chief model privacy device user changes says day updates test exploited confirms "
    "attacker stole adds".split()
)
_SYNONYMS: Final = tuple(
    (re.compile(rf"\b(?:{pattern})\b"), word)
    for pattern, word in (
        (r"a\.i\.", "ai"),
        (r"gnu c library", "glibc"),
        (r"stolen?|steal\w*|exfiltration", "theft"),
        (r"hack\w*|attack\w*|intrusion|breach", "breach"),
        (r"testif\w*|hearing", "testimony"),
        (r"collect\w*|hoovering|fingerprinting|scanned|metadata", "collection"),
        (r"desktops?|devices?", "device"),
        (r"chief|officer", "chief"),
        (r"calls?|called|says?|said|new|ai|report\w*|models?|news|year|users?|codebase", ""),
    )
)


def group_articles(articles: Sequence[Article]) -> list[list[Article]]:
    """Return one list per story, with its most central article first."""
    if not articles:
        return []
    similarity = _compare(articles)
    return [_lead_first(members, articles, similarity) for members in _merge(similarity)]


def _compare(articles: Sequence[Article]) -> Similarity:
    titles = [_title_with_actor(article) for article in articles]
    plain_titles = [_simplify(title) for title in titles]
    names = [_names(title) for title in titles]
    events = [_EVENT_WORDS.intersection(title.split()) for title in plain_titles]
    similarity = _word_overlap(
        [
            f"{title} " * _TITLE_WEIGHT + _simplify(article.summary)
            for title, article in zip(plain_titles, articles, strict=True)
        ]
    )
    for i, article in enumerate(articles):
        for j in range(i):
            score = similarity[i][j]
            shares_name = bool(names[i] & names[j])
            same_publisher = article.publisher == articles[j].publisher
            if (not shares_name and score < _MERGE_WITHOUT_SHARED_NAME) or (
                same_publisher and score < _MERGE_SAME_PUBLISHER
            ):
                score = 0.0
            elif shares_name and events[i] & events[j]:
                score += _SAME_EVENT_BONUS
            similarity[i][j] = similarity[j][i] = score
    return similarity


def _merge(similarity: Similarity) -> list[list[int]]:
    pairs = sorted(
        (
            (score, i, j)
            for i, row in enumerate(similarity)
            for j, score in enumerate(row[:i])
            if score >= _MERGE
        ),
        reverse=True,
    )
    group_of = {i: [i] for i in range(len(similarity))}
    for _, i, j in pairs:
        if group_of[i] is group_of[j]:
            continue
        merged = group_of[i] + group_of[j]
        if _has_centre(merged, similarity):
            for member in merged:
                group_of[member] = merged
    return list({id(group): group for group in group_of.values()}.values())


def _has_centre(members: Sequence[int], similarity: Similarity) -> bool:
    return any(
        all(similarity[centre][other] >= _MIN_TO_CENTRE for other in members) for centre in members
    )


def _lead_first(
    members: Sequence[int], articles: Sequence[Article], similarity: Similarity
) -> list[Article]:
    def priority(member: int) -> tuple[bool, float]:
        is_newsroom = articles[member].origin is Origin.NEWSROOM
        return is_newsroom, sum(similarity[member][other] for other in members)

    return [articles[member] for member in sorted(members, key=priority, reverse=True)]


def _word_overlap(documents: Sequence[str]) -> Similarity:
    vectors: Any = TfidfVectorizer(stop_words="english", sublinear_tf=True).fit_transform(documents)
    overlap: Similarity = (vectors @ vectors.T).toarray().tolist()
    return overlap


def _title_with_actor(article: Article) -> str:
    # Official posts often leave out their own name: "Unauthorized access to a test system".
    if article.origin is Origin.OFFICIAL:
        return f"{article.title} {article.publisher}"
    return article.title


def _names(title: str) -> set[str]:
    return {word.lower() for word in re.findall(r"\b[A-Z][\w-]{2,}", title)} - _COMMON_CAPITALISED


def _simplify(text: str) -> str:
    text = text.lower()
    for pattern, word in _SYNONYMS:
        text = pattern.sub(word, text)
    return text

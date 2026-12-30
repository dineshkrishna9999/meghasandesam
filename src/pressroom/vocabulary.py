"""English word lists that decide what counts as news."""

import re
from typing import Final

_NOT_NEWS: Final = re.compile(
    "|".join(
        (
            r"\b(?:birthday|anniversary|predictions|gift guide|wordle|nyt connections|quiz)\b",
            r"\b(?:deals?|coupons?|promo codes?|sale|shopping|review|ranked|we tested)\b",
            r"\b(?:round.?up|year.in.review|year.ender|biggest announcements|news we announced)\b",
            r"^\[\$\]|stocks are |% off|\bof 20\d\d\b|\bvs\b|\((?:19|20)\d\d\)$",
            r"\bbecame a reality in 20\d\d\b|\bhack week\b|^the year (?:in |ai\b)",
            r"\bcould be\b(?! (?:exploited|affected|compromised)\b)",
            r"\b(?:customer|user) funds\b",
            r"^(?:how to|how long|best|the best|why|what|guide|a guide|check if|i|my) ",
            r"^(?:show|ask|tell) hn|^the \d+ (?:top|best) |^security updates for ",
        )
    ),
    re.IGNORECASE,
)

_EVENT: Final = re.compile(
    r"\b(?:"
    r"breach|intrusion|stole|steal|hack|vulnerab|exploit|cyberattack|zero.day|bug\b|exfiltrat|leak"
    r"|no longer|shuts? down|discontinu|outage|remov|resign|appoint|lays off|testif"
    r"|announc|launch|introduc|releas|rolls out|adds\b|unveil|updates?\b|fixes|patch|expand"
    r"|files\b|bans?\b|sues\b|charge[sd]\b|approve|fine[sd]?\b|investigat|reports?\b|disclos"
    r"|open.sourc|now available|deprecat|supports?\b|compromis|hijack|malicious|flaw"
    r"|incident|hides\b|changes\b|faster|speed(?:s|ing) up|improve|^meet\b"
    r"|end[ -]of[ -]life\b|ends? support\b|breaking changes?\b|retires?\b|sunsets?\b"
    r")",
    re.IGNORECASE,
)

# "OpenSSH 10.7" has no verb, but it is news.
_RELEASE: Final = re.compile(
    r"^[\w.+#-]+(?: [\w.+#-]+){0,2} v?\d+(?:\.\d+)+"
    r"(?: (?:has been |is )?(?:now )?(?:released|available)\b.*)?$",
    re.IGNORECASE,
)
# "2.1" and "2.1.0" pass. "2.1.3" and "2.1.0-rc1" do not, because there are too many of them.
_FEATURE_VERSION: Final = re.compile(
    r"(?:[\w. ]+[ @])?v?(\d+\.\d+(?:\.0)?)(?: \((?:LTS|Current|.+ 20\d\d)\))?"
)


def is_news(title: str) -> bool:
    return _NOT_NEWS.search(title) is None


def describes_event(title: str) -> bool:
    return _EVENT.search(title) is not None or is_release(title)


def is_release(title: str) -> bool:
    return _RELEASE.search(title) is not None


def find_feature_version(title: str) -> str | None:
    match = _FEATURE_VERSION.fullmatch(title.strip())
    return match[1] if match else None

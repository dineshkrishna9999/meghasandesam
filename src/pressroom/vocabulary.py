"""English word lists that decide what counts as news."""

import re
from typing import Final

_NOT_NEWS: Final = re.compile(
    "|".join(
        (
            r"\b(?:birthday|anniversary|predictions|gift guide|wordle|connections|quiz)\b",
            r"\b(?:deals?|coupons?|promo codes?|sale|shopping|review|ranked|we tested)\b",
            r"\b(?:round.?up|year.in.review|year.ender|biggest announcements|news we announced)\b",
            r"^\[\$\]|stocks are |% off|\bof 20\d\d\b|\bvs\b|\((?:19|20)\d\d\)$",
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
    r"|announc|launch|introduc|releas|rolls out|adds\b|unveil|updates?\b|fixes|patches|expand"
    r"|files\b|bans?\b|sues\b|charge[sd]\b|approve|fine[sd]?\b|investigat|reports?\b|disclos"
    r"|raises\b|acquir|data collect"
    r")",
    re.IGNORECASE,
)


def is_news(title: str) -> bool:
    return _NOT_NEWS.search(title) is None


def describes_event(title: str) -> bool:
    return _EVENT.search(title) is not None

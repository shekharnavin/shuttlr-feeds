from app.models import RawFeedItem

BADMINTON_KEYWORDS = [
    "badminton",
    "bwf",
    "world tour",
    "super series",
    "thomas cup",
    "uber cup",
    "sudirman cup",
    "all england",
    "singles",
    "doubles",
    "mixed doubles",
    "shuttle",
    "racket",
]


def is_badminton_related(item: RawFeedItem) -> bool:
    haystack = f"{item.title} {item.content_snippet}".lower()
    return any(keyword in haystack for keyword in BADMINTON_KEYWORDS)

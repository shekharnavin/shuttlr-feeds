import re

import feedparser
import httpx

from app.models import FeedSource, RawFeedItem

# feedparser.parse(url) has no timeout and some sources (e.g. olympics.com's
# RSS endpoint) simply hang instead of erroring, which would stall the whole
# ingestion run since sources are fetched sequentially. Fetching the bytes
# ourselves with httpx gives us a hard timeout. A browser-like User-Agent is
# also required - some sources (e.g. BWF) 403 the default feedparser/httpx UA.
REQUEST_TIMEOUT_SECONDS = 10
REQUEST_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
    )
}


def _clean_html(value: str | None) -> str:
    if not value:
        return ""
    stripped = re.sub(r"<[^>]+>", " ", value)
    return re.sub(r"\s+", " ", stripped).strip()


def fetch_feed_items(source: FeedSource) -> list[RawFeedItem]:
    response = httpx.get(
        source.url,
        headers=REQUEST_HEADERS,
        timeout=REQUEST_TIMEOUT_SECONDS,
        follow_redirects=True,
    )
    response.raise_for_status()

    parsed = feedparser.parse(response.content)
    items: list[RawFeedItem] = []

    for entry in parsed.entries:
        link = getattr(entry, "link", "")
        title = getattr(entry, "title", "")
        if not link or not title:
            continue

        content = getattr(entry, "summary", "") or getattr(entry, "description", "")
        published_at = getattr(entry, "published", None)

        items.append(
            RawFeedItem(
                source=source,
                title=title,
                link=link,
                content_snippet=_clean_html(content),
                published_at=published_at,
            )
        )

    return items

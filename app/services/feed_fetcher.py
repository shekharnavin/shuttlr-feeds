import calendar
import re
from datetime import datetime, timezone

import feedparser
import httpx

from app.models import FeedSource, RawFeedItem

# feedparser.parse(url) has no timeout and some sources simply hang instead
# of erroring, which would stall the whole ingestion run since sources are
# fetched sequentially. Fetching the bytes ourselves with httpx gives us a
# hard timeout. A browser-like User-Agent is also required - some sources
# 403 the default feedparser/httpx UA.
REQUEST_TIMEOUT_SECONDS = 15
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


def _iso_date(entry) -> str | None:
    """Feed dates as ISO 8601 UTC, so stored articles sort by actual date.

    The raw `published` string is RFC 822 ("Wed, 16 Nov 2022 10:14:42 +0000"),
    and sorting those strings orders by weekday name - which is how stories
    from 2022 could sit above this week's.
    """
    parsed = getattr(entry, "published_parsed", None) or getattr(entry, "updated_parsed", None)
    if not parsed:
        return None
    return datetime.fromtimestamp(calendar.timegm(parsed), tz=timezone.utc).isoformat()


def _image_url(entry) -> str | None:
    for key in ("media_content", "media_thumbnail"):
        for media in getattr(entry, key, None) or []:
            url = media.get("url")
            if url and media.get("medium", "image") == "image":
                return url
    for link in getattr(entry, "links", None) or []:
        if link.get("rel") == "enclosure" and str(link.get("type", "")).startswith("image") and link.get("href"):
            return link["href"]
    return None


def _publisher(entry, source: FeedSource) -> str | None:
    if not source.aggregator:
        return None
    feed_source = getattr(entry, "source", None)
    title = feed_source.get("title") if hasattr(feed_source, "get") else None
    return (title or "").strip() or None


def _strip_publisher_suffix(title: str, publisher: str | None) -> str:
    # Google News titles end in " - <Publisher>"; the publisher is shown
    # separately, so drop it from the headline.
    if publisher and title.endswith(f" - {publisher}"):
        return title[: -len(f" - {publisher}")].strip()
    return title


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

        publisher = _publisher(entry, source)
        title = _strip_publisher_suffix(title.strip(), publisher)
        snippet = _clean_html(getattr(entry, "summary", "") or getattr(entry, "description", ""))
        # Aggregator "snippets" just repeat the headline (and the publisher);
        # that is not a summary, so keep none rather than echo the title.
        if source.aggregator and (not snippet or snippet.startswith(title)):
            snippet = ""

        items.append(
            RawFeedItem(
                source=source,
                title=title,
                link=link,
                content_snippet=snippet,
                published_at=_iso_date(entry),
                image_url=_image_url(entry),
                publisher=publisher,
            )
        )

    return items

from typing import Literal

from pydantic import BaseModel, Field


ContentType = Literal["news", "match-result", "player-update", "analysis", "other"]


class FeedSource(BaseModel):
    id: str
    name: str
    url: str
    publisher_url: str
    # News aggregators (Google News) relay other publishers' stories; the
    # item then carries the real publisher in `publisher`.
    aggregator: bool = False
    # Everything in the feed is badminton (a badminton section, or a search
    # for "badminton"), so skip the keyword filter - headlines like
    # "Lakshya Sen wins in Lucknow" never say "badminton" and were dropped.
    badminton_only: bool = False


class RawFeedItem(BaseModel):
    source: FeedSource
    title: str
    link: str
    content_snippet: str
    # ISO 8601 UTC ("2026-11-30T08:52:30+00:00"), so it sorts correctly as a
    # string. Feeds publish RFC 822 dates ("Wed, 16 Nov 2022 ..."), which
    # sort by weekday name, not by date.
    published_at: str | None = None
    image_url: str | None = None
    publisher: str | None = None


class RefinedArticle(BaseModel):
    id: str
    title: str
    summary: str
    source_name: str
    original_link: str
    original_title: str
    published_at: str | None = None
    image_url: str | None = None
    tags: list[str] = Field(default_factory=list)
    relevance_score: int
    content_type: ContentType


class IngestionStats(BaseModel):
    fetched: int = 0
    accepted: int = 0
    stored: int = 0
    duplicates: int = 0
    pruned: int = 0
    failed_sources: list[str] = Field(default_factory=list)
    finished_at: str | None = None

from typing import Literal

from pydantic import BaseModel, Field


ContentType = Literal["news", "match-result", "player-update", "analysis", "other"]


class FeedSource(BaseModel):
    id: str
    name: str
    url: str
    publisher_url: str


class RawFeedItem(BaseModel):
    source: FeedSource
    title: str
    link: str
    content_snippet: str
    published_at: str | None = None


class RefinedArticle(BaseModel):
    id: str
    title: str
    summary: str
    source_name: str
    original_link: str
    original_title: str
    published_at: str | None = None
    tags: list[str] = Field(default_factory=list)
    relevance_score: int
    content_type: ContentType


class IngestionStats(BaseModel):
    fetched: int = 0
    accepted: int = 0
    stored: int = 0
    duplicates: int = 0

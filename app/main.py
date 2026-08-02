from fastapi import FastAPI, Query

from app.models import RefinedArticle
from app.services.ingestion import ingest_feeds
from app.services.repository import read_articles

app = FastAPI(title="Badminton Feed AI API", version="1.0.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/articles")
def get_articles(
    limit: int = Query(default=20, ge=1, le=100),
    source: str | None = None,
    tag: str | None = None,
) -> dict[str, list[RefinedArticle] | int]:
    articles = read_articles()

    if source:
        normalized_source = source.lower()
        articles = [
            article
            for article in articles
            if article.source_name.lower() == normalized_source
        ]

    if tag:
        normalized_tag = tag.lower()
        articles = [
            article
            for article in articles
            if normalized_tag in [article_tag.lower() for article_tag in article.tags]
        ]

    return {
        "items": articles[:limit],
        "count": min(len(articles), limit),
    }


@app.post("/api/admin/ingest")
def run_ingestion() -> dict[str, object]:
    stats = ingest_feeds()
    return {
        "message": "Ingestion completed.",
        "stats": stats.model_dump(),
    }

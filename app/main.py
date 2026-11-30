import logging
import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI, Query

from app.config import settings
from app.models import IngestionStats, RefinedArticle
from app.services.ingestion import ingest_feeds
from app.services.repository import read_articles

logger = logging.getLogger("shuttlr-feeds")

# One refresh at a time: the scheduled run and a manual POST must not write
# articles.json concurrently.
_ingest_lock = threading.Lock()
_last_run: IngestionStats | None = None
_stop = threading.Event()


def _run_ingest() -> IngestionStats | None:
    global _last_run
    if not _ingest_lock.acquire(blocking=False):
        return None
    try:
        _last_run = ingest_feeds()
        logger.info("news refresh: %s", _last_run.model_dump())
        return _last_run
    except Exception:
        logger.exception("news refresh failed")
        return None
    finally:
        _ingest_lock.release()


def _refresh_loop() -> None:
    # Runs immediately (so a fresh start never serves old news for an hour),
    # then every INGEST_INTERVAL_MINUTES. A daemon thread, so it needs no cron
    # or extra scheduler package and stops with the process.
    while not _stop.is_set():
        _run_ingest()
        _stop.wait(settings.ingest_interval_minutes * 60)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if settings.ingest_interval_minutes > 0:
        threading.Thread(target=_refresh_loop, name="news-refresh", daemon=True).start()
    yield
    _stop.set()


app = FastAPI(title="Badminton Feed AI API", version="1.1.0", lifespan=lifespan)


@app.get("/health")
def health() -> dict[str, object]:
    return {
        "status": "ok",
        "refresh_interval_minutes": settings.ingest_interval_minutes,
        "last_refresh": _last_run.model_dump() if _last_run else None,
    }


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
    stats = _run_ingest()
    if stats is None:
        return {"message": "A refresh is already running; try again shortly."}
    return {
        "message": "Ingestion completed.",
        "stats": stats.model_dump(),
    }

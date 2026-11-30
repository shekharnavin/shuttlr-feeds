import re
from datetime import datetime, timedelta, timezone

from app.config import settings
from app.data.feed_sources import FEED_SOURCES
from app.models import IngestionStats, RefinedArticle
from app.services.ai_refiner import article_id, refine_item
from app.services.badminton_filter import is_badminton_related
from app.services.feed_fetcher import fetch_feed_items
from app.services.repository import read_articles, save_articles


def _published(item: RefinedArticle) -> datetime | None:
    if not item.published_at:
        return None
    try:
        value = datetime.fromisoformat(item.published_at)
    except ValueError:
        # Articles stored before dates were normalised hold RFC 822 strings.
        try:
            from email.utils import parsedate_to_datetime

            value = parsedate_to_datetime(item.published_at)
        except (TypeError, ValueError):
            return None
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def _sort_articles(items: list[RefinedArticle]) -> list[RefinedArticle]:
    # Newest day first; within a day, stories with a summary or their own
    # photo lead, so headline-only aggregator items (often minutes newer)
    # don't push the readable ones off the top of the app's list.
    oldest = datetime.min.replace(tzinfo=timezone.utc)

    def key(item: RefinedArticle):
        published = _published(item) or oldest
        rich = bool(item.summary) or bool(item.image_url)
        return (published.date(), rich, published)

    return sorted(items, key=key, reverse=True)


_STOPWORDS = {"the", "a", "an", "to", "of", "in", "on", "for", "and", "at", "as", "over", "with", "by", "from", "is", "its"}


def _title_words(title: str) -> set[str]:
    # Crude stems (drop a plural "s", keep 6 letters) so "threatens" matches
    # "threaten", "Malaysian" matches "Malaysia" and "finals" matches "final".
    words = re.findall(r"[a-z0-9]+", title.lower())
    return {w.rstrip("s")[:6] for w in words if w not in _STOPWORDS and len(w) > 2}


def _same_story(a: set[str], b: set[str]) -> bool:
    # Five outlets running "Malaysia threatens Thomas & Uber Cup boycott"
    # is one story, not five. Overlap of distinctive headline words, scored
    # against the shorter headline.
    if not a or not b:
        return False
    return len(a & b) / min(len(a), len(b)) >= 0.6


def _is_fresh(item: RefinedArticle, cutoff: datetime) -> bool:
    published = _published(item)
    return published is not None and published >= cutoff


def ingest_feeds() -> IngestionStats:
    cutoff = datetime.now(timezone.utc) - timedelta(days=settings.max_article_age_days)
    existing = read_articles()
    kept = [article for article in existing if _is_fresh(article, cutoff)]
    stats = IngestionStats(pruned=len(existing) - len(kept))

    known_ids = {article.id for article in kept}
    # Headlines from the last couple of days, for the same-story check.
    story_cutoff = datetime.now(timezone.utc) - timedelta(days=2)
    recent_titles = [
        _title_words(article.title)
        for article in kept
        if (_published(article) or cutoff) >= story_cutoff
    ]
    new_articles: list[RefinedArticle] = []

    for source in FEED_SOURCES:
        try:
            feed_items = fetch_feed_items(source)
        except Exception:
            stats.failed_sources.append(source.id)
            continue

        stats.fetched += len(feed_items)
        # Newest first, capped - a broad search can return a hundred stories
        # and each new one may cost an Ollama call.
        feed_items.sort(key=lambda item: item.published_at or "", reverse=True)
        taken = 0

        for item in feed_items:
            if taken >= settings.max_items_per_source:
                break
            if not item.published_at or item.published_at < cutoff.isoformat():
                continue
            if not source.badminton_only and not is_badminton_related(item):
                continue

            stats.accepted += 1
            # Check before refining: re-summarising every known story on every
            # run made each refresh as slow as the first.
            if article_id(item) in known_ids:
                stats.duplicates += 1
                continue
            # Sources run richest-first, so the copy already kept is the one
            # with a summary and photo.
            words = _title_words(item.title)
            if any(_same_story(words, seen) for seen in recent_titles):
                stats.duplicates += 1
                continue

            refined = refine_item(item)
            known_ids.add(refined.id)
            recent_titles.append(words)
            new_articles.append(refined)
            stats.stored += 1
            taken += 1

    save_articles(_sort_articles(new_articles + kept)[: settings.max_stored_articles])
    stats.finished_at = datetime.now(timezone.utc).isoformat()
    return stats

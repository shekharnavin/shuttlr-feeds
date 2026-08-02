from app.data.feed_sources import FEED_SOURCES
from app.models import IngestionStats, RefinedArticle
from app.services.ai_refiner import refine_item
from app.services.badminton_filter import is_badminton_related
from app.services.feed_fetcher import fetch_feed_items
from app.services.repository import read_articles, save_articles


def _sort_articles(items: list[RefinedArticle]) -> list[RefinedArticle]:
    return sorted(items, key=lambda item: item.published_at or "", reverse=True)


def ingest_feeds() -> IngestionStats:
    existing_articles = read_articles()
    existing_ids = {article.id for article in existing_articles}
    new_articles: list[RefinedArticle] = []
    stats = IngestionStats()

    for source in FEED_SOURCES:
      try:
        feed_items = fetch_feed_items(source)
      except Exception:
        continue

      stats.fetched += len(feed_items)

      for item in feed_items:
        if not is_badminton_related(item):
          continue

        stats.accepted += 1
        refined = refine_item(item)

        if refined.id in existing_ids:
          stats.duplicates += 1
          continue

        existing_ids.add(refined.id)
        new_articles.append(refined)
        stats.stored += 1

    save_articles(_sort_articles(new_articles + existing_articles))
    return stats

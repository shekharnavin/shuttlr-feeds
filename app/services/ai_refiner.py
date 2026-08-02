import json
import re

import httpx

from app.config import settings
from app.models import RawFeedItem, RefinedArticle

# Same local model server shuttlr-backend already runs for AI fixture
# generation (see fixtureAiService.js) - reused here instead of a paid API,
# so this only needs Ollama to be up, not a per-service API key.
OLLAMA_TIMEOUT_SECONDS = 30

CONTENT_TYPES = {"news", "match-result", "player-update", "analysis", "other"}


def _article_id(item: RawFeedItem) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", item.title.lower()).strip("-")
    return f"{item.source.id}-{slug[:50]}"


def _fallback_article(item: RawFeedItem) -> RefinedArticle:
    snippet = item.content_snippet[:240].strip()
    return RefinedArticle(
        id=_article_id(item),
        title=item.title,
        summary=snippet or "Badminton update from an external source.",
        source_name=item.source.name,
        original_link=item.link,
        original_title=item.title,
        published_at=item.published_at,
        tags=["badminton"],
        relevance_score=75,
        content_type="news",
    )


def _build_prompt(item: RawFeedItem) -> str:
    return json.dumps(
        {
            "instruction": (
                "Create a factual title, a short summary, tags, a relevance "
                "score from 1 to 100, and a content type."
            ),
            "source_name": item.source.name,
            "original_title": item.title,
            "original_link": item.link,
            "published_at": item.published_at,
            "content_snippet": item.content_snippet,
        }
    )


def _refined_from_ollama(item: RawFeedItem) -> RefinedArticle:
    response = httpx.post(
        f"{settings.ollama_base_url.rstrip('/')}/api/chat",
        json={
            "model": settings.ollama_model,
            "stream": False,
            "format": "json",
            "keep_alive": "10m",
            "options": {"temperature": 0.2, "num_predict": 400},
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You refine badminton sports feed items for a news app. "
                        "Return ONLY a JSON object with keys: title (string), "
                        "summary (string, 1-2 sentences), tags (array of strings), "
                        "relevance_score (number 1-100), content_type (one of "
                        '"news", "match-result", "player-update", "analysis", "other"). '
                        "No markdown, no text outside the JSON object."
                    ),
                },
                {"role": "user", "content": _build_prompt(item)},
            ],
        },
        timeout=OLLAMA_TIMEOUT_SECONDS,
    )
    response.raise_for_status()

    content = response.json()["message"]["content"]
    parsed = json.loads(content)

    content_type = parsed.get("content_type", "news")
    if content_type not in CONTENT_TYPES:
        content_type = "news"

    return RefinedArticle(
        id=_article_id(item),
        title=str(parsed["title"]).strip() or item.title,
        summary=str(parsed["summary"]).strip(),
        source_name=item.source.name,
        original_link=item.link,
        original_title=item.title,
        published_at=item.published_at,
        tags=parsed.get("tags") or ["badminton"],
        relevance_score=max(1, min(int(parsed.get("relevance_score", 80)), 100)),
        content_type=content_type,
    )


def refine_item(item: RawFeedItem) -> RefinedArticle:
    try:
        return _refined_from_ollama(item)
    except Exception:
        # Ollama down, model not pulled, malformed JSON, timeout, etc. - a
        # feed item still ships with the raw snippet rather than the whole
        # ingestion run failing over one bad model response.
        return _fallback_article(item)

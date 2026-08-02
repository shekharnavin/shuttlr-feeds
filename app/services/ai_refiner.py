import json
import re

from openai import OpenAI

from app.config import settings
from app.models import RawFeedItem, RefinedArticle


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


def refine_item(item: RawFeedItem) -> RefinedArticle:
    if not settings.openai_api_key:
        return _fallback_article(item)

    client = OpenAI(api_key=settings.openai_api_key)

    try:
        response = client.responses.create(
            model=settings.openai_model,
            input=[
                {
                    "role": "system",
                    "content": [
                        {
                            "type": "input_text",
                            "text": (
                                "You refine badminton sports feed items for a news app. "
                                "Return strict JSON only."
                            ),
                        }
                    ],
                },
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "input_text",
                            "text": json.dumps(
                                {
                                    "instruction": (
                                        "Create a factual title, a short summary, tags, "
                                        "a relevance score from 1 to 100, and a content type."
                                    ),
                                    "source_name": item.source.name,
                                    "original_title": item.title,
                                    "original_link": item.link,
                                    "published_at": item.published_at,
                                    "content_snippet": item.content_snippet,
                                }
                            ),
                        }
                    ],
                },
            ],
            text={
                "format": {
                    "type": "json_schema",
                    "name": "refined_badminton_article",
                    "schema": {
                        "type": "object",
                        "additionalProperties": False,
                        "properties": {
                            "title": {"type": "string"},
                            "summary": {"type": "string"},
                            "tags": {"type": "array", "items": {"type": "string"}},
                            "relevance_score": {"type": "number"},
                            "content_type": {
                                "type": "string",
                                "enum": [
                                    "news",
                                    "match-result",
                                    "player-update",
                                    "analysis",
                                    "other",
                                ],
                            },
                        },
                        "required": [
                            "title",
                            "summary",
                            "tags",
                            "relevance_score",
                            "content_type",
                        ],
                    },
                }
            },
        )

        parsed = json.loads(response.output_text)

        return RefinedArticle(
            id=_article_id(item),
            title=parsed["title"],
            summary=parsed["summary"],
            source_name=item.source.name,
            original_link=item.link,
            original_title=item.title,
            published_at=item.published_at,
            tags=parsed.get("tags", ["badminton"]),
            relevance_score=max(1, min(int(parsed.get("relevance_score", 80)), 100)),
            content_type=parsed.get("content_type", "news"),
        )
    except Exception:
        return _fallback_article(item)

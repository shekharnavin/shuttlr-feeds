import json

from app.config import ARTICLES_FILE, DATA_DIR
from app.models import RefinedArticle


def _ensure_storage() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not ARTICLES_FILE.exists():
        ARTICLES_FILE.write_text("[]", encoding="utf-8")


def read_articles() -> list[RefinedArticle]:
    _ensure_storage()
    payload = json.loads(ARTICLES_FILE.read_text(encoding="utf-8"))
    return [RefinedArticle.model_validate(item) for item in payload]


def save_articles(articles: list[RefinedArticle]) -> None:
    _ensure_storage()
    ARTICLES_FILE.write_text(
        json.dumps([article.model_dump() for article in articles], indent=2),
        encoding="utf-8",
    )

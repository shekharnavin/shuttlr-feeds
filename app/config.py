from pathlib import Path
import os

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
ARTICLES_FILE = DATA_DIR / "articles.json"


class Settings:
    port: int = int(os.getenv("PORT", "4000"))
    # Same local Ollama instance shuttlr-backend already uses for fixture
    # generation - one model server for the whole monorepo instead of a
    # separate paid API key per service.
    ollama_base_url: str = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
    ollama_model: str = os.getenv("OLLAMA_MODEL", "llama3.2:3b")
    app_base_url: str = os.getenv("APP_BASE_URL", "http://localhost:4000")
    # The service refreshes itself: once at start-up, then on this interval.
    # 0 turns the background refresh off (POST /api/admin/ingest still works).
    ingest_interval_minutes: int = int(os.getenv("INGEST_INTERVAL_MINUTES", "60"))
    # Older stories are dropped on every refresh, so the app never shows
    # stale news even if a source goes quiet.
    max_article_age_days: int = int(os.getenv("MAX_ARTICLE_AGE_DAYS", "21"))
    max_items_per_source: int = int(os.getenv("MAX_ITEMS_PER_SOURCE", "15"))
    max_stored_articles: int = int(os.getenv("MAX_STORED_ARTICLES", "60"))


settings = Settings()

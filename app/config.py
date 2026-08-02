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


settings = Settings()

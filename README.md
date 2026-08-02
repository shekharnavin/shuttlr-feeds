# Badminton Feed AI API

This Python project ingests badminton-related external feeds, refines the content with AI, keeps the original article link, and exposes a clean API for your app.

## What it does

- Pulls RSS or Atom feed items from badminton sources
- Keeps only badminton-related articles
- Uses a local Ollama model to rewrite titles and summaries into app-friendly content
- Preserves the original article link and source name
- Exposes API endpoints your mobile or web app can call
- Stores processed content in a local JSON file for a simple first version

## Tech stack

- FastAPI
- Uvicorn
- feedparser
- Ollama (same local model server shuttlr-backend uses for fixture generation), called over HTTP via httpx

## Project structure

- `app/main.py`: API entry point
- `app/config.py`: environment configuration
- `app/models.py`: data models
- `app/data/feed_sources.py`: source feed configuration
- `app/services/feed_fetcher.py`: feed download and normalization
- `app/services/badminton_filter.py`: badminton relevance filter
- `app/services/ai_refiner.py`: AI content refinement
- `app/services/repository.py`: local article storage
- `app/services/ingestion.py`: ingestion pipeline

## API endpoints

### `GET /health`

Returns service health.

### `GET /api/articles`

Returns processed badminton articles.

Query parameters:

- `limit`: default `20`
- `source`: optional source name filter
- `tag`: optional tag filter

### `POST /api/admin/ingest`

Pulls the configured feeds, filters, refines, and stores new content.

## Article response example

```json
{
  "id": "bwf-indonesia-open-finals",
  "title": "Indonesia Open finals set after strong semi-final performances",
  "summary": "A concise AI-refined summary for your app users.",
  "source_name": "BWF",
  "original_link": "https://bwfworldtour.bwfbadminton.com/example-article",
  "original_title": "Original source title",
  "published_at": "2026-07-22T08:00:00+00:00",
  "tags": ["badminton", "bwf", "tournament"],
  "relevance_score": 94,
  "content_type": "news"
}
```

The original publisher link is intentionally preserved in `original_link` so your app can show proper source attribution.

## Setup

1. Create a virtual environment:

```powershell
python -m venv .venv
```

2. Activate it:

```powershell
.venv\Scripts\Activate.ps1
```

3. Install dependencies:

```powershell
pip install -r requirements.txt
```

4. Create your environment file:

```powershell
Copy-Item .env.example .env
```

5. Make sure Ollama is running locally with the configured model pulled (defaults to `llama3.2:3b` - the same model shuttlr-backend uses for fixture generation):

```powershell
ollama pull llama3.2:3b
```

6. Run the API:

```powershell
uvicorn app.main:app --reload --port 4000
```

## Notes

- If Ollama is unreachable or the model call fails for any reason, the project still works using a safe fallback summary flow (the raw feed snippet, untouched).
- This first version stores data in `data/articles.json`.
- You can later add cron or APScheduler for automatic background ingestion.

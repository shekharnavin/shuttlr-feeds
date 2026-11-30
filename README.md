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

Returns service health, the refresh interval, and the last refresh's stats
(`last_refresh.failed_sources` lists any source that could not be fetched).

### `GET /api/articles`

Returns processed badminton articles.

Query parameters:

- `limit`: default `20`
- `source`: optional source name filter
- `tag`: optional tag filter

### `POST /api/admin/ingest`

Pulls the configured feeds, filters, refines, and stores new content. Not
needed in normal use: the service refreshes by itself (see below).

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
- **Automatic refresh:** the service fetches news on start-up and then every
  `INGEST_INTERVAL_MINUTES` (default `60`; `0` turns it off), in a background
  thread - no cron needed. Stories older than `MAX_ARTICLE_AGE_DAYS` (default
  `21`) are dropped on each refresh.
- Sources live in `app/data/feed_sources.py`. RSS feeds stop working without
  notice; if the app's news goes stale, check `failed_sources` on `/health`.

## Docker

### Local development

The local image runs Uvicorn with reload enabled. It expects Ollama to run on
the host machine and reaches it through `host.docker.internal`.

```bash
cp .env.docker.example .env.docker
docker compose --env-file .env.docker up --build
```

API: `http://localhost:4000`

On Linux, the compose file adds the `host.docker.internal:host-gateway` mapping
so the container can reach a host Ollama instance.

### Production image

Build the production image with:

```bash
docker build -f Dockerfile.prod -t shuttlr-feeds:prod .
```

For the Coolify deployment used by Shuttlr, configure:

```env
PORT=4000
OLLAMA_BASE_URL=http://shuttlr-ollama:11434
OLLAMA_MODEL=llama3.2:3b
APP_BASE_URL=https://feeds.shuttlr.in
```

Use `Dockerfile.prod` as the Dockerfile location and expose container port
`4000`. Do not publish an Ollama host port; `shuttlr-ollama` is the private
Docker network alias.

The application writes processed feed data to `/app/data/articles.json`.
Production deployments should mount persistent storage at `/app/data` so data
survives container replacement/redeployment.

The production container intentionally runs a single Uvicorn worker while the
repository is backed by one JSON file. Multiple worker processes could race on
writes to that file.

### Production Compose

An optional production Compose definition is provided:

```bash
cp .env.prod.example .env.prod
docker compose --env-file .env.prod -f docker-compose.prod.yml up -d --build
```

For Coolify's normal **Dockerfile** build pack, `docker-compose.prod.yml` is not
required; it is included for direct Docker deployments and parity testing.

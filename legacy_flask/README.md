# Netflix Content Intelligence & Recommendation Platform

A Flask-based content discovery and analytics portfolio application built from the supplied Netflix CSV. It combines searchable catalog records, TF-IDF/cosine-similarity recommendations, explicit genre/type preference matching, a browser-persisted watchlist, dataset-driven analytics, CSV/PDF exports and a JSON REST API.

> **Project scope:** This is an independent portfolio project, not an official Netflix product and not connected to Netflix's live catalog or user accounts. Recommendation and preference scores are ranking indicators derived from available metadata; they are not probabilities of enjoyment. The app does not infer viewing history.

## Features

### Content discovery
- Full-width horizontal navigation: Home, TV Shows, Movies, Latest, Discover, Recommendations, My List and Analytics.
- Responsive dark streaming-inspired interface with wide artwork cards and mobile navigation.
- Search across title, director, cast, genre, country, summary, tags, writer and languages where the source fields exist.
- Combined filters for content type, genre, country, release year, Netflix-added year, IMDb score range, runtime, content rating, director and cast, with removable active-filter chips.
- Sorting by title, release year, IMDb score, IMDb votes and **Netflix addition date**.
- Search suggestions, result counts, active query parameters and pagination.
- Image fallback sequence: Netflix Image URL → Poster URL → local SVG placeholder.
- Content details with available metadata and validated HTTPS external links.

### My List
- Save and remove titles from content cards and detail pages.
- Browser `localStorage` persistence, duplicate prevention and saved-title count.
- Dedicated My List page and clear-list action.
- No account, backend user profile or viewing-history collection.

### Recommendations
- Existing TF-IDF content representation and cosine similarity are preserved.
- Feature matrix is built once at application startup; no full pairwise matrix is stored.
- Similar-title explanations use shared source metadata such as genre, director, cast and country.
- A separate preference ranker uses genres and content types explicitly selected by the user.
- Preference selections are stored locally in the browser. The preference match score is a ranking score, not a predicted probability.

### Analytics and exports
- Dataset-derived KPIs for titles, movies, series, genres, countries and IMDb scores.
- Chart.js visualizations for content type, genres, countries, release years, Netflix additions, IMDb score ranges and content ratings.
- Analytics filters for content type, genre, country, release year, minimum IMDb score and content rating.
- Selectable chart values link to corresponding discovery filters.
- Filtered catalog CSV export.
- Filter-aware PDF analytics report generated with ReportLab.

### Engineering
- Flask application factory and Blueprints.
- Separate dataset, recommendation and analytics services.
- Consistent JSON response envelopes, validation and HTTP status codes.
- Environment-based configuration, secure cookie defaults, structured logging and production debug disabled by default.
- Pytest test suite with temporary fixture datasets.
- Dockerfile and Docker Compose configuration for Linux deployment.

## Dataset inspection

The source file is `data/Netflix dataset.csv`. It was read with ISO-8859-1 fallback and contains 9,425 records and 29 columns. The normalized catalog has no exact duplicate rows removed.

| Check | Observed result |
|---|---:|
| Records | 9,425 |
| Columns | 29 |
| Movies | 7,010 |
| Series | 2,415 |
| Distinct genre labels | 28 |
| Distinct country labels | 36 |
| Average available IMDb score | 6.96 |
| Records with IMDb score | 9,417 |
| Missing summaries | 5 |
| Missing directors | 2,305 |
| Parseable release years | 9,217 |
| Parseable Netflix addition dates | 9,425 |

Optional metadata is not filled with invented values. The source CSV is not modified. Release year and numeric rating helper fields are calculated in memory.

## Technology stack

- Python 3.12 baseline
- Flask 3.1
- Pandas 2.2
- NumPy 1.26
- Scikit-learn 1.5
- TF-IDF Vectorizer and cosine similarity
- HTML5, CSS3 and JavaScript ES6+
- Chart.js 4 (loaded from CDN for charts)
- ReportLab for PDF exports
- Pytest and Flask test client
- Gunicorn and Docker for Linux deployment

Exact dependency versions are pinned in `requirements.txt`; the deployment-only Gunicorn dependency is in `requirements-production.txt`.

## Architecture

```text
Browser
  ├── Jinja templates + responsive CSS
  ├── app.js (navigation, search suggestions, My List)
  ├── preferences.js (preference selection and recommendations)
  └── analytics.js (Chart.js, chart drill-down)
          │ HTTP / JSON
          ▼
Flask application factory (app.py)
  ├── routes/web_routes.py
  ├── routes/api_routes.py
  └── services/
       ├── data_service.py             CSV normalization, filtering, serialization
       ├── recommendation_service.py   TF-IDF and preference rankers
       └── analytics_service.py        filtered Pandas aggregations
          │
          ▼
  data/Netflix dataset.csv
```

## Installation on Windows (PowerShell)

Install **Python 3.12 (64-bit)** first. Python 3.9 is not the supported baseline for this release.

Open PowerShell in the extracted project folder:

```powershell
py -3.12 --version
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If PowerShell blocks script activation for the current terminal session, run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

Start the local development server:

```powershell
python app.py
```

Open `http://127.0.0.1:5000`.

Health check: `http://127.0.0.1:5000/api/health`.

## Environment configuration

Copy `.env.example` to `.env` and update values as needed. `python-dotenv` loads the file when the app starts.

```text
APP_ENV=development
SECRET_KEY=replace-with-a-long-random-secret
DATASET_PATH=data/Netflix dataset.csv
FLASK_DEBUG=0
LOG_LEVEL=INFO
HOST=127.0.0.1
PORT=5000
```

For production, set `APP_ENV=production` and provide a `SECRET_KEY` with at least 32 characters. Never commit `.env` or real secrets.

## REST API

All JSON endpoints use a consistent envelope such as `{"success": true, "data": ...}`.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Application and dataset health |
| GET | `/api/stats` | Catalog KPIs |
| GET | `/api/content` | Paginated and filterable catalog |
| GET | `/api/content?ids=1,2,3` | Look up saved content IDs in request order |
| GET | `/api/content/<id>` | One content record |
| GET | `/api/search?q=<query>` | Search results and title suggestions |
| GET | `/api/suggestions?q=<query>` | Lightweight title suggestions |
| GET | `/api/recommendations/<id>` | TF-IDF similar titles |
| GET | `/api/recommendations/personalized?genres=Drama&types=Movie` | Explicit preference-ranked titles |
| GET | `/api/analytics/overview` | Chart data and KPIs; accepts discovery filters |
| GET | `/api/analytics/genres` | Top genre counts |
| GET | `/api/analytics/countries` | Top country counts |
| GET | `/api/analytics/years` | Release-year counts |
| GET | `/api/filters` | Available filter values |
| GET | `/api/content/export.csv` | Filtered content CSV attachment |
| GET | `/api/analytics/report.pdf` | Filter-aware PDF report |

Common catalog query parameters include `q`, `type`, `genre`, `country`, `year`, `min_rating`, `max_rating`, `runtime`, `view_rating`, `added_year`, `director`, `cast`, `sort`, `page` and `per_page`.

## Testing

Install the development dependencies, activate `.venv`, then run:

```powershell
python -m pytest -q
```

The tests use small temporary CSV fixtures. They cover page routes, the health API, catalog APIs, filters, recommendations, analytics, CSV/PDF exports, missing data and optional dataset columns.

## Docker deployment (Linux host)

Create a `.env` file in the project root and provide a strong secret:

```text
SECRET_KEY=replace-with-a-random-secret-at-least-32-characters-long
```

Then run:

```bash
docker compose up --build -d
```

The container serves the app on port `8000` using Gunicorn. This repository does not claim a public deployment; hosting, domain, TLS and production monitoring must be configured separately.

## Screenshots

Add screenshots of the running application here after capturing the home, discovery, recommendations, My List and analytics pages locally.

## Known limitations

- My List and selected preferences are stored per browser in `localStorage`; they do not sync across browsers or devices.
- The dataset is a static CSV snapshot and is not a live Netflix feed.
- Chart.js is loaded from a CDN, so chart rendering requires an internet connection. Tabular data and API endpoints remain available without charts.
- Remote poster URLs may be unavailable; the local placeholder fallback is used when both source image fields fail.
- The app has not been deployed publicly.
- Browser-level responsive and end-to-end verification must be performed on the target machine; Pytest is the automated backend verification path.

## Future enhancements

- Optional database-backed watchlists for multi-device use.
- Automated model evaluation and offline recommendation metrics.
- More advanced hybrid ranking after user preference data is explicitly collected with consent.
- CI workflow for linting, tests and Docker image builds.
- Accessibility audit with automated browser tooling.

## Project boundary

`teja.py` is kept as the separate investment portfolio application and is not imported by this Netflix application. `legacy_original/` preserves the earlier Netflix Flask implementation for reference.


## AI Analyst chat

The application includes a catalog-grounded **Netflix AI Analyst** at `/ai-analyst`.
It can answer catalog questions, summarize dataset metrics, retrieve genre matches,
and use the existing content-based engine for similar-title recommendations.
Conversation history is stored in the current browser's local storage; it is not a
server-side multi-user chat database.

### Local catalog mode (no API key required)

The AI Analyst works without an external provider key. In this mode, deterministic
answers are calculated from the loaded CSV and the existing analytics and recommendation
services. This is useful for local development and automated tests.

### Enable generated AI responses (optional)

1. Copy `.env.example` to `.env`.
2. Set `AI_PROVIDER` to `openai`, `anthropic`, or `gemini`.
3. Set `AI_API_KEY` in `.env` (never in browser JavaScript, templates, or source control).
4. Set `AI_MODEL` to a model enabled for your provider. For OpenAI-compatible gateways,
   set `AI_BASE_URL` as well.
5. Restart Flask. Visit `/api/chat/status` to check whether the server detects a configured provider.

Example OpenAI-compatible configuration:

```dotenv
AI_PROVIDER=openai
AI_API_KEY=your-server-side-key
AI_MODEL=gpt-4o-mini
AI_BASE_URL=https://api.openai.com/v1
AI_TIMEOUT_SECONDS=25
```

The provider adapters use server-side HTTP calls and a timeout. If the provider is
unavailable, the chat falls back to a local catalog-grounded answer. Analytics values
and title recommendations are retrieved from backend services; arbitrary AI-generated
SQL is never executed. Chat prompts are capped at 2,000 characters, recent history is
capped before provider requests, and the chat endpoint has a process-local rate guard.
For a public multi-worker deployment, add a shared rate limiter at the reverse proxy or
infrastructure layer. Conversation history currently remains in the user's browser.

## CI validation

GitHub Actions runs the test suite, compiles Python files, and builds the Docker image
on pushes and pull requests to `main` and `master`. The workflow is in
`.github/workflows/ci.yml`.

## Current implementation notes

- Implemented in this upgrade: dataset-grounded AI Analyst, optional OpenAI/Anthropic/Gemini
  provider adapters, browser-local conversation history, responsive chat interface,
  chat API validation, provider status endpoint, basic process-local rate limiting, and CI.
- Requires configuration: live generated AI answers require a valid provider API key and
  a model available to that account. Local catalog Q&A works without a key.
- Not included: server-side authenticated multi-user conversation storage, streaming token
  responses, distributed rate limiting, and a separate vector database. The current
  catalog retrieval uses safe existing dataset search and recommendation functions.


This is an independent portfolio project using a Netflix catalog dataset. It is not affiliated with, endorsed by, or sponsored by Netflix.

## Upgrade: persistent AI Analyst and data operations

The latest upgrade adds a SQLite-backed persistence layer at `DATABASE_PATH` (default `instance/nci.sqlite3`). Conversation records are scoped to a random browser-session identifier stored in the signed Flask session cookie. This provides per-browser isolation without account registration. It is **not** a full user-account system; add registration/login and a user table before exposing shared accounts.

- `GET /api/csrf` returns a session-bound CSRF token. Send it as `X-CSRF-Token` for conversation mutations, chat streaming and dataset uploads.
- `GET /api/conversations` lists the current browser session's conversations; `GET /api/conversations/<id>` reads one; `PATCH` renames; `DELETE` removes it.
- `POST /api/chat/stream` emits Server-Sent Events (`delta` and `done`) and persists the user/assistant turns. The current implementation emits the completed provider answer in SSE chunks; upstream provider token streaming is not yet enabled.
- `GET /data-management` provides the CSV/XLSX import UI. `POST /api/data/import` validates required columns and records missing-title/duplicate checks, then activates the new in-memory dataset only after validation. The original source CSV is not overwritten. The active imported file path is persisted so the imported dataset is reloaded after restart.
- `GET /api/data/imports` returns the latest import history.
- Chat request limits are stored in SQLite so multiple Gunicorn workers sharing the same database file share the limit. For horizontally scaled deployments, replace this with Redis or a managed rate-limit store.
- Security response headers are added; state-changing endpoints require the CSRF header. Flask's signed session cookie remains the browser-session boundary.

### Local setup (Windows PowerShell)

```powershell
# From the folder containing app.py; activate your Python 3.12 venv first.
python -m pip install -r requirements.txt
Copy-Item .env.example .env
# Edit .env and set a long random SECRET_KEY. Keep AI_API_KEY blank for local catalog mode.
python app.py
```

Open `http://127.0.0.1:5000/`, `/ai-analyst`, and `/data-management`. Check `http://127.0.0.1:5000/api/health` for dataset status.

### Docker

```bash
cp .env.example .env
# Set SECRET_KEY to a long random value in .env
docker compose build
docker compose up -d
docker compose ps
curl http://localhost:8000/api/health
docker compose logs -f
```

The `nci_data` volume persists SQLite state and imported files. The image runs Gunicorn as a non-root user and has a health check.

### Render deployment

A `render.yaml` Blueprint is included. Push the project to a GitHub repository, create a new Blueprint in Render, select that repository, review the persistent-disk plan/cost, and deploy. Set `AI_API_KEY` in Render's environment settings only if live provider responses are wanted. After deployment, verify `/api/health`, `/`, `/ai-analyst`, and `/data-management`, then inspect Render logs. Do not commit `.env` or provider keys.

### Current scope and limitations

- Browser-session ownership is implemented; user registration, password reset, account recovery and cross-device accounts are not included.
- SSE delivery is implemented, but provider responses are currently collected before being emitted as chunks; true upstream token streaming is future work.
- Token usage is not yet displayed because provider usage metadata is not normalized across all three adapters.
- SQLite persistence is appropriate for a single persistent-volume instance. Use PostgreSQL for multi-instance/high-concurrency deployment and Redis for distributed rate limiting.
- Automated tests for the Flask routes still need to be run in an environment with the pinned requirements installed. The current offline build environment could not install Flask, so no claim is made that the complete pytest suite passed here.

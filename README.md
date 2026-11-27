# ScreenScope — Streaming Content Intelligence

A full-stack portfolio application for exploring a supplied Netflix catalog snapshot with content discovery, metadata-based recommendations, interactive analytics, dataset imports, exports and a dataset-grounded AI Analyst.

> **Data scope:** this application analyzes the CSV dataset included with the project. It does not connect to Netflix's internal systems and does not report live Netflix availability, viewing activity or platform performance.

## Technology stack

| Layer | Technology |
|---|---|
| Frontend | React 18, Vite, JavaScript/JSX, React Router, Axios |
| Visualizations | Recharts |
| Icons and UI | Lucide React, custom responsive CSS |
| Backend | Python 3.12, FastAPI, Uvicorn, Pydantic |
| Data analytics | Pandas, NumPy, scikit-learn |
| Recommendations | TF-IDF and cosine similarity, reused from the original project |
| Persistence | SQLAlchemy 2, PostgreSQL in Docker/production, SQLite for local development |
| Schema migrations | Alembic |
| Reports and imports | ReportLab, CSV, XLSX/openpyxl |
| Quality | Pytest, Vitest, React Testing Library |
| Deployment | Docker Compose, GitHub Actions |

## Existing functionality preserved

The ScreenScope frontend uses a horizontal top navigation and streaming-style content rails. The Netflix catalog is a supplied source dataset, not an official Netflix product integration. The `legacy_flask/` directory is a complete reference copy of the source Flask/Jinja application. The modern backend reuses copied domain modules in `backend/app/domain_services/`, including the original dataset normalization/filtering, Pandas analytics, TF-IDF recommendation engine, dataset-grounded local AI mode and ReportLab PDF generation. The source Netflix CSV is retained at `data/Netflix dataset.csv`.

| Existing capability | Modern implementation |
|---|---|
| Catalog listing, advanced filters, lexical relevance search, pagination and comparison | `GET /api/v1/content`, `/search`, `/search/semantic`, `/filters` |
| Title detail | `GET /api/v1/content/{content_id}` |
| Similar-title recommendation with reason labels | `GET /api/v1/recommendations/{content_id}` |
| Preference-based recommendation | `GET /api/v1/recommendations/personalized` |
| Dataset analytics, business insights and validated release-trend assessment | `GET /api/v1/analytics/overview`, `/analytics/insights`, `/analytics/release-forecast` |
| CSV export | `GET /api/v1/content/export.csv` |
| PDF analytics report | `GET /api/v1/analytics/report.pdf` |
| AI Analyst and chat persistence | `/api/v1/ai/*` |
| Account registration/login | `/api/v1/auth/*` |
| User-specific watchlist | `/api/v1/watchlist` |
| Dataset preview/import/history | `/api/v1/datasets/*` |

## Project structure

```text
.
├── backend/
│   ├── app/
│   │   ├── api/                 # Versioned FastAPI routes
│   │   ├── core/                # Settings, token/password security
│   │   ├── db/                  # SQLAlchemy engine and Base
│   │   ├── domain_services/     # Reused original data/AI/analytics/recommender code
│   │   ├── models/              # User, chat, watchlist, import and setting models
│   │   ├── repositories/        # Catalog data access facade
│   │   ├── schemas/             # Pydantic contracts
│   │   ├── services/            # Runtime, import, export, application service layer
│   │   └── main.py              # FastAPI application
│   ├── alembic/                 # Database migrations
│   ├── tests/
│   └── requirements.txt
├── frontend/
│   ├── src/components/          # Navigation, layout and reusable cards
│   ├── src/context/             # Authentication context
│   ├── src/pages/               # Dashboard, discovery, analytics, AI, dataset, etc.
│   ├── src/services/            # Axios API client
│   └── src/styles/              # Responsive dark design system
├── data/                        # Original catalog and imported datasets
├── analytics/                   # SQL analytics, EDA notebook, generated data products
├── docs/                        # Architecture, migration, data dictionary and QA notes
├── legacy_flask/                # Unmodified source application snapshot
├── .env.example
└── docker-compose.yml
```

## Local development on Windows (PowerShell)

For a beginner-friendly, copy-and-run setup from extraction through both servers, see [`docs/WINDOWS_STARTUP_GUIDE.md`](docs/WINDOWS_STARTUP_GUIDE.md).

Use stable Python 3.12 (the Docker/CI baseline) or Python 3.13, plus Node.js 20 or newer. Python 3.15 is not a verified runtime for this project; the original Windows environment crashed inside Pandas date parsing.

### 1. Create and activate the Python environment

From the project root in PowerShell. This project does not require the optional `py` launcher. The commands below look for a standard per-user Python 3.12 installation first, then Python 3.13:

```powershell
$python = "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe"
if (-not (Test-Path $python)) { $python = "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe" }
if (-not (Test-Path $python)) { throw "Install stable Python 3.12 or 3.13 from python.org, then run this setup again." }
& $python --version
& $python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r backend\requirements.txt
```

Check that `python --version` shows Python 3.12.x or 3.13.x after activation. Do not reuse a virtual environment that was created with Python 3.15; create a fresh `.venv` with the stable interpreter instead.

### 2. Configure environment variables

```powershell
Copy-Item .env.example .env
```

For local development the default SQLite database is sufficient. Change `SECRET_KEY` to a long random value. Set `ADMIN_EMAILS` to a comma-separated list of account email addresses that may replace the shared catalog (for example, `ADMIN_EMAILS=you@example.com`). Register using one of those addresses to receive administrator access. The optional AI provider can be configured using `AI_PROVIDER`, `AI_API_KEY` and `AI_MODEL`. The application remains usable in local catalog mode without an external AI key.

### 3. Start FastAPI

Open a PowerShell terminal at the project root:

```powershell
$env:PYTHONPATH = "backend"
python -m uvicorn app.main:app --app-dir backend --reload --host 127.0.0.1 --port 8000
```

API documentation: <http://127.0.0.1:8000/docs>

Health check: <http://127.0.0.1:8000/api/v1/health>

### 4. Start React + Vite

Open a second PowerShell terminal at the project root:

```powershell
cd frontend
npm install
npm run dev
```

Open <http://localhost:5173>.

Vite proxies `/api` requests to the FastAPI server at `http://127.0.0.1:8000` during local development.

## Authentication and user data

Register an account from the application. Passwords are stored as salted `scrypt` hashes. API access tokens are HMAC-signed, expire after the configured lifetime, and are sent as bearer tokens. The watchlist and AI conversations are associated with the authenticated user. Do not expose the signing secret or provider API credentials in the frontend.

For a real production deployment, use HTTPS, a strong unique `SECRET_KEY`, a managed PostgreSQL database, a secret manager, backups, request-level observability, and a formal security review. The current access-token approach stores the token in browser local storage; an HttpOnly cookie/BFF architecture is a worthwhile hardening step before handling sensitive user information.

## AI Analyst

The backend retains the original catalog-grounded local response mode and supports OpenAI-compatible, Gemini and Anthropic providers through environment configuration. When a provider key is configured, the streaming endpoint uses provider-side SSE streaming. Without a key, the deterministic local catalog answer is returned as a single SSE result event; it is not falsely presented as token-by-token model streaming. If a provider stream fails, the endpoint attempts a local catalog fallback.

Dataset-grounded context is assembled by the Python domain service. The AI is instructed not to invent catalog details. Response metadata may include a dataset snapshot reference and matching title record IDs. A configured external provider is required for generative, open-ended AI responses; local mode is intentionally limited to supported catalog questions and deterministic dataset summaries.

## Dataset imports

CSV and XLSX imports require `Title` and `Series or Movie`. Uploads are size/row limited, parsed and validated as a candidate dataset, and the TF-IDF recommendation index is built before the active in-memory catalog changes. A failed validation leaves the active catalog unchanged. Successful uploads are stored separately under `data/imports/`; the source CSV is not overwritten. Import history and the active dataset path are persisted in the database.

The import history and active catalog are application-wide because successful imports change the shared catalog. Both dataset replacement and import-history access are restricted to email addresses listed in `ADMIN_EMAILS`. Keep that list limited to trusted maintainers.

## Database migrations

Local development automatically creates missing tables for convenience. For managed deployments, apply the Alembic migration from the backend directory:

```powershell
cd backend
$env:PYTHONPATH = (Get-Location).Path
python -m alembic upgrade head
```

For PostgreSQL set `DATABASE_URL`, for example:

```text
postgresql+psycopg://streamiq:YOUR_PASSWORD@localhost:5432/streamiq
```

## Tests and quality checks

From the project root with the virtual environment active:

```powershell
$env:PYTHONPATH = "backend"
python -m pytest backend\tests -q
```

Frontend checks:

```powershell
cd frontend
npm install
npm test
npm run build
```

Additional analytics assets live in `analytics/`: load the catalog into a local SQLite database with `python analytics/load_sqlite.py`, run the SQL examples in `analytics/sql/queries.sql`, and execute `analytics/notebooks/netflix_catalog_eda.ipynb` in Jupyter. The generated `analytics/output/` folder contains the latest reproducible quality report, data dictionary and business-insight summary. Rebuild those outputs with `python analytics/generate_analysis.py`.

A successful Python test run does not automatically prove that every interaction has been manually checked in a browser. See `docs/QA_REPORT.md` for checks run while preparing this archive and `docs/QA_CHECKLIST.md` for the remaining manual browser checks. `docs/PORTFOLIO_DEMO_SCRIPT.md` provides a short recording walkthrough.

## Docker Compose

1. Copy `.env.example` to `.env`.
2. Set a unique `SECRET_KEY` (at least 32 characters), a strong `POSTGRES_PASSWORD`, trusted `ADMIN_EMAILS`, and your optional AI settings.
3. Ensure `FRONTEND_ORIGINS` matches the origin where the frontend is served.
4. Run:

```powershell
docker compose up --build
```

Open <http://localhost:8080>. The backend is not published directly by Compose; its API is reverse-proxied through the frontend container. PostgreSQL data and uploaded datasets use named volumes.

## Limitations to keep in mind

- The Flask source is retained for reference and regression comparison; it is not part of the new runtime.
- Semantic search uses TF-IDF relevance over catalog metadata. It is not a neural embedding model or a claim of human-like semantic understanding.
- Release-trend forecasting uses rolling holdout validation and withholds forecast values if it does not beat a simple baseline. It forecasts historical title release counts only, never viewing activity or engagement.
- The catalog domain services are reused from the original project rather than rewritten from scratch.
- Release-trend assessment can intentionally return no forecast when the available history is too incomplete or the candidate model fails out-of-time validation. This is a data-quality safeguard, not a broken chart.
- `Base.metadata.create_all()` is used at application startup for convenient local development. Use Alembic as the controlled schema migration path for production.
- The watchlist and conversation endpoints require login; public catalog browsing and analytics do not.
- Dataset replacement and import-history endpoints require an authenticated account whose email is listed in `ADMIN_EMAILS`. The frontend hides the upload form from non-admin users, and the backend enforces this restriction independently.
- The AI provider streaming adapters are implemented but require valid credentials and live provider testing to verify vendor-side model/stream compatibility.
- Deployment has not been performed. Add screenshots and a live URL only after you deploy and verify them.

## Portfolio description

**ScreenScope** is a full-stack catalog analytics portfolio application built with FastAPI, React, Vite, PostgreSQL/SQLite and Python. It combines advanced catalog filtering, TF-IDF relevance search, explainable content recommendations, side-by-side comparisons, SQL/EDA workbooks, quality reporting, interactive analytics, safe CSV/XLSX imports, PDF/CSV exports, account-specific watchlists and a dataset-grounded AI Analyst.

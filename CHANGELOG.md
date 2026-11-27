# Changelog

## 1.0.0 — FastAPI + React migration foundation

- Preserved the original Flask/Jinja application under `legacy_flask/`.
- Reused the original Netflix dataset normalization, filtering, analytics, TF-IDF recommendation, local AI and PDF report services.
- Added FastAPI `/api/v1` endpoints and automatic OpenAPI documentation.
- Added SQLAlchemy models for accounts, conversations, messages, watchlists, dataset imports and application settings.
- Added scrypt password hashing and HMAC-signed expiring bearer tokens.
- Added React + Vite + JSX pages for dashboard, discovery, detail, recommendations, analytics, AI Analyst, dataset studio, watchlist, authentication and settings.
- Added user-scoped watchlists and chat history.
- Added dataset preview, CSV/XLSX validation and import history.
- Added real provider-side SSE adapters for configured OpenAI, Gemini and Anthropic endpoints, with a local catalog fallback.
- Added PDF/CSV exports, Docker Compose, Nginx SPA/API proxy, Alembic scaffolding and CI workflows.

## Professional analytics and UX upgrade

- Added an SQLite analytics schema, loader and 18-query SQL cookbook.
- Added a reproducible EDA notebook, generated data dictionary, data-quality report and dataset-derived business insights.
- Added TF-IDF relevance search over catalog metadata, more advanced filters, title comparison and recommendation reason labels.
- Added dynamic business insights and a conservative release-trend assessment that withholds projections when the candidate model fails a holdout baseline.
- Added frontend integration tests and clearer dashboard/dataset loading, empty and error states.
- Corrected README guidance for administrator-only dataset import, documented deployment and manual QA steps, and expanded CI analytics checks.

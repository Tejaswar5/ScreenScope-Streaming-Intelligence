# Flask-to-FastAPI migration map

| Existing Flask implementation | New implementation | Migration strategy |
|---|---|---|
| `app.py`, `config.py` | `backend/app/main.py`, `backend/app/core/config.py` | New ASGI lifecycle and Pydantic settings |
| `routes/api_routes.py` | `backend/app/api/router.py` | API routes moved to `/api/v1` |
| `routes/web_routes.py`, Jinja templates | React pages under `frontend/src/pages/` | UI rewritten in JSX; original templates retained under `legacy_flask/` |
| `services/data_service.py` | `backend/app/domain_services/data_service.py` | Reused without changing catalog normalization/filter behavior |
| `services/recommendation_service.py` | `backend/app/domain_services/recommendation_service.py` | TF-IDF/cosine similarity preserved |
| `services/analytics_service.py` | `backend/app/domain_services/analytics_service.py` | Pandas aggregations preserved |
| `services/ai_service.py` | `backend/app/domain_services/ai_service.py` | Dataset context/local fallback/provider adapters reused; true provider streaming added separately |
| `services/report_service.py` | `backend/app/domain_services/report_service.py` | ReportLab PDF generator reused |
| SQLite `Persistence` | SQLAlchemy entities and Alembic | New relational models; old persistence module retained in legacy source |
| Browser localStorage watchlist | `watchlist_items` table | Account-owned persistent watchlist |
| Browser session conversations | `conversations`, `chat_messages` tables | Account-owned persistent history |
| `/api/data/import` | `/api/v1/datasets/import` | Candidate validation before activation; import record persisted |
| Flask CI/Docker | Root `.github/workflows/ci.yml`, Docker Compose | Reworked around backend and frontend containers |

The full original project remains available under `legacy_flask/` for comparison and recovery.

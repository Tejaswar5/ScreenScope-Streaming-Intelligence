# Architecture

## Runtime topology

```mermaid
flowchart TD
  Browser[React + Vite / Browser] -->|REST / SSE| API[FastAPI /api/v1]
  API --> Auth[Authentication and authorization]
  API --> Services[Application services]
  Services --> Domain[Preserved Python domain services]
  Domain --> CSV[Netflix dataset CSV / Pandas]
  Domain --> ML[TF-IDF / cosine similarity]
  Services --> DB[(PostgreSQL or SQLite)]
  Services --> AI[OpenAI / Gemini / Anthropic]
  Services --> PDF[ReportLab PDF]
```

## Request flow

- React uses one Axios client with a bearer-token interceptor.
- FastAPI routers validate request payloads with Pydantic and resolve authenticated users through dependencies.
- SQLAlchemy repositories/models persist user, chat, watchlist and import metadata.
- Catalog analytics, filtering and recommendation computations stay in the reused Python domain services.
- AI prompts receive a bounded, dataset-derived context object; the application does not expose arbitrary SQL or code execution to the model.
- Dataset imports are parsed to a candidate DataFrame, validated, and indexed before switching the current process to the candidate dataset.

## Persistence

PostgreSQL is configured as the Compose/production database. SQLite is the default local development database. The active dataset is stored as a file and its path is persisted in `app_settings`; catalog rows are not redundantly copied to relational tables. Imported files should be on persistent storage shared by application instances if horizontal scaling is enabled.

## Security boundaries

- Passwords use salted scrypt hashes.
- API tokens are HMAC signed and have an expiration claim.
- Account-owned conversations and watchlist items are queried using both the resource identifier and authenticated `user_id`.
- Dataset replacement and import-history access require an authenticated account whose email is included in the server-side `ADMIN_EMAILS` allow-list. Uploads also require an accepted extension, byte cap, row cap, and required columns.
- CORS is configured using an explicit allow-list.
- Provider secrets remain server-side.

Before public production deployment, add finer-grained role management if needed, token revocation/refresh, a managed secret store, observability, backups, and a formal penetration/security review. The current administrator allow-list is environment-based, not a full role-management console.

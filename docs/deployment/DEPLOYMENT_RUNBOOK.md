# Deployment runbook (Docker Compose + PostgreSQL)

This repository contains a Docker Compose deployment configuration. This runbook is an operational checklist; it does not imply the application has been deployed to a public host.

## Required secrets and environment

1. Create a unique `SECRET_KEY` with at least 32 random characters.
2. Set a strong `POSTGRES_PASSWORD` that is URL-safe or correctly URL-encoded in `DATABASE_URL`.
3. Set `ADMIN_EMAILS` to trusted administrator account emails only.
4. Set `FRONTEND_ORIGINS` to the final HTTPS frontend origin(s), without broad wildcards.
5. Set `AI_PROVIDER`, `AI_API_KEY` and `AI_MODEL` only when a live provider has been selected and billing is understood.
6. Keep `.env` out of Git and image layers. Use a managed secret store on cloud hosts.

## Build and start

```bash
docker compose config
docker compose build --no-cache
docker compose up -d
docker compose ps
docker compose logs --tail=150 backend frontend db
```

The Compose frontend is exposed on port 8080. The Nginx container proxies `/api/` to the backend service. PostgreSQL and imported datasets use named volumes.

## First-run database migration

The current FastAPI lifespan creates missing ORM tables in non-production mode. For production, apply the Alembic migration explicitly before traffic is sent. Use a one-off backend container with the production environment loaded:

```bash
docker compose run --rm backend sh -lc 'cd /app/backend && PYTHONPATH=/app/backend alembic upgrade head'
```

If the backend image uses a different working directory, inspect `backend/Dockerfile` and adjust that command before production use.

## Smoke checks

- `GET /api/v1/health` via the frontend proxy returns `dataset_loaded: true` and a connected database.
- `GET /api/v1/stats` returns the expected catalog totals.
- Register, login, watchlist and AI conversation endpoints work over HTTPS.
- Admin-only dataset upload returns 403 for ordinary users.
- CSV and PDF downloads use correct content types.
- Logs contain no credentials or private prompt content.
- Database and imported-file volumes are backed up and restore-tested.

## Rollback

Keep the previous image tag and take a consistent database backup before schema upgrades. Roll back application images independently from database changes; do not delete or recreate the PostgreSQL volume as a routine rollback.

## Hosting caveats

A cloud deployment also needs an externally reachable managed database or persistent PostgreSQL volume, TLS termination, a secret manager, backups, monitoring and a configured health check. Do not treat a successful local `docker compose up` as proof of production readiness.

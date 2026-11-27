# Complete upgrade notes

## Implemented in this archive

1. Existing discovery, recommendation, analytics and export code is retained. The `discover.html` Jinja dictionary access collision is fixed with bracket notation.
2. AI Analyst uses an SSE endpoint and stores chat turns in SQLite, scoped to the current signed browser session. The frontend synchronizes server history and retains a local cache.
3. Conversation CRUD endpoints support list, read, rename and delete. Mutations require a session-bound CSRF token.
4. SQLite-backed rate events are shared across application workers using the same database file.
5. CSV and XLSX import is available at `/data-management`. Required columns are checked, missing titles and duplicate rows are reported, failed imports do not replace the active dataset, and successful imports preserve the original CSV while recording import history.
6. Active imported dataset path is persisted and reloaded at application startup.
7. Security headers, upload size cap, non-root Docker runtime, persistent Docker volume, container health checks, CI static checks and Render Blueprint are included.

## Verification performed in the build workspace

- Python compileall: passed.
- Node syntax check for `static/js/chat.js`: passed.
- SQLite persistence, session isolation, shared rate guard, import history and metadata smoke checks: passed.
- ZIP integrity: passed.
- Full Flask pytest suite: not run because Flask was not installed and package downloads were unavailable in the build workspace. Install `requirements.txt` locally and run `python -m pytest -q` before deployment.

## Explicit limitations

- There is no user registration/login system; conversations are isolated by browser session.
- SSE transport emits response chunks after the provider has completed; upstream token streaming is not implemented yet.
- Provider token usage is not surfaced in the chat UI.
- SQLite should be replaced by PostgreSQL and rate limiting by Redis for multi-instance scale.
- Hosting deployment must be completed by the project owner using their GitHub/Render account and environment secrets.

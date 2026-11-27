# Quality assurance report — upgraded ScreenScope project

**Audit scope:** Uploaded project archive, reconstructed source tree, implemented upgrades, and final regression checks.  
**Verification environment:** Linux container; Python 3.13.5, Pandas 2.2.3, NumPy 2.3.5, scikit-learn 1.8.0, FastAPI 0.128.2, SQLAlchemy 2.0.50, pytest 9.0.2, Node 22.16.0, npm 10.9.2.

## Implemented in this upgrade

- Added an 18-query SQLite analytics cookbook, a reusable SQLite loader and a query validator.
- Added a reproducible Pandas EDA notebook, plus an executed notebook copy for the supplied dataset.
- Generated a data-quality report, field-level data dictionary, analysis summary JSON and dataset-derived business insights.
- Added API endpoints for business insights, guarded release-trend forecast assessment and TF-IDF catalog relevance search.
- Added advanced catalog filters for format, genre, country, release year, Netflix-added year, runtime and IMDb score range.
- Added side-by-side comparison for up to three titles, recommendation reason labels and relevance score disclosure.
- Improved analytics and dataset-studio loading, error, empty and admin-only states; added dashboard loading/empty feedback.
- Corrected README guidance to reflect that dataset replacement and import history are restricted to configured `ADMIN_EMAILS` accounts.
- Added/updated Windows PowerShell startup guide, deployment runbook, manual QA checklist, portfolio demo script, CI workflow and changelog.
- Kept the original Flask application as a legacy reference rather than mixing it into the FastAPI runtime.

## Checks completed

| Check | Result | Notes |
|---|---|---|
| Backend Python compilation | PASS | `compileall` over `backend/app` and `backend/tests`. |
| Backend automated tests | PASS | **13 tests passed** on a fresh SQLite database. |
| Advanced API smoke tests | PASS | Health, business insights, release forecast and TF-IDF relevance search each returned HTTP 200. |
| Dataset load | PASS | Supplied CSV loaded as 9,425 rows and 29 source columns. |
| SQL analytics loader | PASS | Normalized 9,425 catalog rows into `netflix_titles` in a generated SQLite database. |
| SQL cookbook | PASS | All 18 SQL statements executed successfully against the loaded SQLite database. |
| EDA notebook | PASS | All 16 notebook cells executed with no notebook error outputs. |
| Generated analysis artifacts | PASS | Data-quality report, business-insights report, data dictionary and summary JSON regenerated from the included CSV. |
| Frontend JSX syntax | PASS | 19 JS/JSX files parsed with TypeScript's TSX parser, with no parse diagnostics. |
| Frontend relative imports | PASS | 42 relative import references resolved to local files. |
| GitHub Actions workflow YAML | PASS | Workflow YAML parsed; it is configured to run backend tests/analytics and frontend tests/build on GitHub-hosted runners. No remote GitHub Actions run was triggered from this environment. |
| Docker Compose YAML | PASS | Compose file parsed. |
| npm install / Vitest / Vite production build | NOT VERIFIED | npm dependency installation timed out in this environment; the frontend test suite and production bundle could not be executed here. The scripts and CI steps are configured. |
| Browser / mobile end-to-end QA | NOT VERIFIED | No completed frontend build was available for browser walkthrough. Use `docs/QA_CHECKLIST.md` after installing packages locally. |
| Live AI provider | NOT VERIFIED | Requires the project owner's own provider key, billing and live network call. Local catalog-mode AI behavior is covered by backend tests. |
| Docker runtime / PostgreSQL | NOT VERIFIED | Docker is not installed in this audit environment. Compose and deployment instructions are included, but no container or cloud deployment is claimed. |
| Screenshots / demo recording | NOT CREATED | Authentic screenshots and a video should be captured from the owner's running, tested application; none are fabricated or represented as real browser evidence. A 90-second walkthrough script is included. |

## Dataset facts and interpretation

- 9,425 records and 29 source columns.
- Movies: 7,010 (74.4%); Series: 2,415 (25.6%).
- Exact duplicate rows: 0. There are 9,166 distinct title strings; repeated title strings are not automatically removed because alternate editions/remakes can share a name.
- IMDb score is available for 9,417 records; mean score is approximately 6.96/10.
- Boxoffice is missing in 5,671 rows (60.17%); Metacritic Score in 5,343 (56.69%); Production House in 5,032 (53.39%).
- Genre and country columns are multi-value fields; tag counts may exceed the number of titles.
- The source does not contain Netflix views, watch time, impressions, retention, engagement or revenue.

## Forecasting safeguard

The release-trend assessment compares a candidate three-year moving average with a last-observation baseline using expanding-window holdout validation. On this snapshot, the moving-average candidate does not beat the baseline (holdout MAE is 170.0 for both). The API returns `withheld_unreliable` and no future estimates. This is the intended guardrail; the endpoint does not invent demand, viewing or engagement forecasts.

## Remaining actions before portfolio publication

1. On Windows, install Python 3.12/3.13 and Node.js 22, then follow the root README to set up a fresh virtual environment and `npm install`.
2. Run `python -m pytest backend\tests -q`, `npm test` and `npm run build` locally.
3. Start backend and Vite, then finish every item in `docs/QA_CHECKLIST.md` in Chrome at desktop, tablet and 375px mobile widths.
4. Configure a live AI provider key privately in `.env` and verify it with one non-sensitive catalog question. Do not paste or commit credentials.
5. With Docker installed, run `docker compose config`, build Compose services, apply the Alembic migration and smoke-test PostgreSQL using `docs/deployment/DEPLOYMENT_RUNBOOK.md`.
6. Capture genuine dashboard, discover, analytics, AI Analyst and Dataset Studio screenshots and a short recording only after those checks pass; add a deployment URL only after a real deployment and backup/restore test.

**Conclusion:** The backend and analytics additions are code- and test-verified. The frontend has passed static syntax/import checks but is not yet end-to-end verified because npm installation timed out in the audit environment. Live provider, browser, Docker/PostgreSQL and cloud deployment checks remain environment-dependent.

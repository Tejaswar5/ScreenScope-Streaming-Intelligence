# Manual release verification checklist

Run these checks locally after installing `requirements.txt` and starting Flask. Mark each item only after observing the result in the browser.

## Core navigation and discovery
- [ ] Home opens and featured cards navigate to details.
- [ ] TV Shows and Movies show the matching content type.
- [ ] Latest opens the latest-sorted catalog.
- [ ] Discover loads; `?type=Series` and `?type=Movie` do not return 500.
- [ ] Search returns matching catalog records and suggestions.
- [ ] Genre, country, year, rating, director and cast filters combine correctly.
- [ ] Sort and pagination preserve active filters.
- [ ] Detail pages show metadata and similar-title recommendations.
- [ ] My List add/remove/clear works and persists after browser refresh.
- [ ] Recommendation page returns catalog titles for selected genres/types.
- [ ] Analytics charts/KPIs update with supported filters.
- [ ] CSV export rows match the active filters.
- [ ] PDF export opens and reflects the selected analytics filters.

## AI Analyst
- [ ] Chat page opens without an API key and reports local catalog mode.
- [ ] Ask a dataset count question and verify the number against the dataset.
- [ ] Ask a recommendation question and confirm every returned title exists.
- [ ] Send a follow-up question and verify prior messages are considered.
- [ ] Refresh the page; server-stored conversation history is restored.
- [ ] Rename and delete a conversation; verify changes after refresh.
- [ ] Try a second browser profile; it must not read the first profile's conversations.
- [ ] If an AI key is configured, test provider response and fallback with an invalid key.

## Dataset management
- [ ] Open `/data-management`.
- [ ] Upload a valid CSV and confirm the loaded row count and quality report.
- [ ] Upload a valid XLSX and confirm the same.
- [ ] Upload a file missing `Title` or `Series or Movie`; it must fail without changing the active catalog.
- [ ] Upload an unsupported extension and a file over the size limit; both must be rejected.
- [ ] Confirm import history shows success and failure entries.
- [ ] Restart Flask; the last successful import should remain active.
- [ ] Confirm `data/Netflix dataset.csv` remains unchanged.

## Release and deployment
- [ ] `python -m pytest -q` passes in the configured Python 3.12 environment.
- [ ] `docker compose build` completes.
- [ ] `docker compose up -d` reports the service healthy.
- [ ] `/api/health` returns HTTP 200 and `dataset_loaded: true`.
- [ ] Restart the container and confirm imported data and conversations persist.
- [ ] GitHub Actions CI is green on the default branch.
- [ ] Production logs contain no secrets or API key values.
- [ ] Verify live pages and `/api/health` after deployment.

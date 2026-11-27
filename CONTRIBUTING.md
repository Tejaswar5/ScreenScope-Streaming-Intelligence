# Contributing

1. Create a feature branch.
2. Keep catalog computations in domain/application services, not route handlers or React components.
3. Add/adjust a Pytest test for backend behavior and a Vitest test for frontend behavior.
4. Run backend tests and frontend build before opening a pull request.
5. Never commit `.env`, API keys, generated database files, imported customer datasets, or build artifacts.
6. Update README or architecture documentation when API contracts or runtime configuration change.


## Analytics artifacts

Regenerate the data dictionary, data-quality report and business insights with `python analytics/generate_analysis.py`. Rebuild the local SQL database with `python analytics/load_sqlite.py`, then run `python analytics/validate_sql.py`. The generated SQLite database is ignored by Git; commit only the reproducible scripts and text/CSV artifacts when appropriate.

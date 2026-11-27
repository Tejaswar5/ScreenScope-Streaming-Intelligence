# ScreenScope Data Analytics Workbench

The analytics folder provides a reproducible SQL and Python analysis layer for the included Netflix catalog snapshot. It is separate from the FastAPI runtime so that data analysts can explore the data without running the web application.

## 1. Rebuild the data-quality and insight outputs

From the repository root:

```powershell
python analytics/generate_analysis.py
```

The script writes:

- `analytics/output/DATA_QUALITY_REPORT.md`
- `analytics/output/BUSINESS_INSIGHTS.md`
- `analytics/output/DATA_DICTIONARY.csv`

These outputs are calculated from the CSV present at execution time. Never copy results into a resume without rerunning the report against the exact dataset version you used.

## 2. Create the SQLite analytics database

```powershell
python analytics/load_sqlite.py
```

The loader removes exact duplicate rows (if any), assigns an integer `content_id`, converts source column names to snake_case, and writes `analytics/output/streamiq_analytics.sqlite3`. It does not alter the original CSV. Open the DB in DB Browser for SQLite or run the queries in `sql/queries.sql`.

The loader normalizes the two date fields to ISO-8601 before storing them, so SQLite date functions work. Query 06 reports the mean; median values are calculated in the EDA notebook.

## 3. Run the EDA notebook

Install the optional analytics packages:

```powershell
python -m pip install -r analytics/requirements.txt
jupyter lab analytics/notebooks/netflix_catalog_eda.ipynb
```

The notebook includes missingness, duplicates, movie/series comparisons, genre counts, release-year trends and catalog-addition dates. It does not infer Netflix viewing counts. An executed evidence copy for the supplied CSV is saved at `output/netflix_catalog_eda_executed.ipynb`. To create a fresh executed copy after changing the data, run `jupyter nbconvert --to notebook --execute analytics/notebooks/netflix_catalog_eda.ipynb --output netflix_catalog_eda_executed.ipynb --output-dir analytics/output --ExecutePreprocessor.timeout=120` from the repository root.

## 4. Forecasting guardrails

The API endpoint `/api/v1/analytics/release-forecast` uses an expanding-window holdout and compares a moving-average candidate against a last-observation baseline. It suppresses future point estimates unless the candidate beats the baseline by at least 10%. The forecast scope is catalog title-release counts only. It is not a forecast of user viewing, engagement, demand, or Netflix platform performance.

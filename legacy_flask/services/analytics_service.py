"""Dataset-derived analytics aggregation."""
from __future__ import annotations

from collections import Counter
from typing import Any

import pandas as pd

from services.data_service import DatasetService


class AnalyticsService:
    def __init__(self, dataset: DatasetService):
        self.dataset = dataset

    def overview(self, params: dict[str, Any] | None = None) -> dict[str, Any]:
        """Return chart series and KPIs calculated from the current filter selection."""
        frame = self.dataset.filter_frame(params or {}) if params else self.dataset.frame
        stats = self.dataset.stats(frame)
        type_counts = frame.get("Series or Movie", pd.Series("Unknown", index=frame.index)).fillna("Unknown").astype(str).value_counts()

        genre_counts: Counter[str] = Counter()
        for value in frame["Genre"].dropna() if "Genre" in frame.columns else []:
            genre_counts.update(self.dataset._split_values(value))

        country_counts: Counter[str] = Counter()
        for value in frame["Country"].dropna() if "Country" in frame.columns else []:
            country_counts.update(self.dataset._split_values(value))

        year_series = pd.to_numeric(frame.get("_release_year", pd.Series(dtype="float64")), errors="coerce").dropna()
        year_counts = year_series.astype(int).value_counts().sort_index()

        added_dates = frame.get("_netflix_added_date", pd.Series(dtype="datetime64[ns]"))
        added_dates = pd.to_datetime(added_dates, errors="coerce").dropna()
        added_year_counts = added_dates.dt.year.astype(int).value_counts().sort_index()

        ratings = pd.to_numeric(frame.get("_imdb_numeric", pd.Series(dtype="float64")), errors="coerce").dropna()
        rating_bins = [0, 2, 4, 6, 8, 10]
        rating_labels = ["0–2", "2–4", "4–6", "6–8", "8–10"]
        rating_counts = pd.cut(
            ratings, bins=rating_bins, labels=rating_labels, include_lowest=True, right=True
        ).value_counts().reindex(rating_labels, fill_value=0)

        content_rating_values = frame["View Rating"].fillna("Not rated").astype(str).str.strip().str.upper() if "View Rating" in frame.columns else pd.Series(dtype="object")
        content_rating_values = content_rating_values.replace({"NOT RATED": "Not rated", "N/A": "Not rated", "NAN": "Not rated"})
        content_rating_counts = content_rating_values.value_counts().head(12)

        genre_top = genre_counts.most_common(7)
        genre_other = sum(count for _name, count in genre_counts.most_common()[7:])
        genre_distribution_labels = [name for name, _count in genre_top]
        genre_distribution_values = [int(count) for _name, count in genre_top]
        if genre_other:
            genre_distribution_labels.append("Other")
            genre_distribution_values.append(int(genre_other))

        quality = {
            "exact_duplicate_rows_removed": int(self.dataset.exact_duplicates_removed),
            "missing_summary": int(frame["Summary"].isna().sum()) if "Summary" in frame.columns else None,
            "missing_director": int(frame["Director"].isna().sum()) if "Director" in frame.columns else None,
            "missing_imdb_score": int(frame["_imdb_numeric"].isna().sum()),
            "valid_release_years": int(year_series.notna().sum()),
        }

        return {
            "stats": stats,
            "filtered": bool(params),
            "filter_count": sum(1 for key, value in (params or {}).items() if str(value).strip() and key not in {"page", "sort"}),
            "type_distribution": {"labels": type_counts.index.tolist(), "values": [int(value) for value in type_counts.tolist()]},
            "genre_distribution": {"labels": genre_distribution_labels, "values": genre_distribution_values},
            "top_genres": {"labels": [name for name, _ in genre_counts.most_common(10)], "values": [int(value) for _, value in genre_counts.most_common(10)]},
            "top_countries": {"labels": [name for name, _ in country_counts.most_common(10)], "values": [int(value) for _, value in country_counts.most_common(10)]},
            "release_years": {"labels": [str(int(year)) for year in year_counts.index.tolist()], "values": [int(value) for value in year_counts.tolist()]},
            "netflix_additions": {"labels": [str(int(year)) for year in added_year_counts.index.tolist()], "values": [int(value) for value in added_year_counts.tolist()]},
            "rating_distribution": {"labels": rating_labels, "values": [int(rating_counts[label]) for label in rating_labels]},
            "content_rating_distribution": {"labels": content_rating_counts.index.tolist(), "values": [int(value) for value in content_rating_counts.tolist()]},
            "data_quality": quality,
        }

    def genres(self) -> dict[str, Any]:
        return self.overview()["top_genres"]

    def countries(self) -> dict[str, Any]:
        return self.overview()["top_countries"]

    def years(self) -> dict[str, Any]:
        return self.overview()["release_years"]

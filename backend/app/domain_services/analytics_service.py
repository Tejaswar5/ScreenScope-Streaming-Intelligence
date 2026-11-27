"""Dataset-derived analytics aggregation."""
from __future__ import annotations

from collections import Counter
from typing import Any

import pandas as pd

from .data_service import DatasetService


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

    def business_insights(self) -> dict[str, Any]:
        """Return concise, descriptive insights calculated from the active catalog."""
        frame = self.dataset.frame
        total = int(len(frame))
        types = frame.get("Series or Movie", pd.Series(dtype="object")).fillna("Unknown").astype(str)
        type_counts = types.value_counts()
        ratings = pd.to_numeric(frame.get("_imdb_numeric"), errors="coerce")
        rating_by_type = []
        for content_type, group in frame.groupby("Series or Movie", dropna=False):
            values = pd.to_numeric(group.get("_imdb_numeric"), errors="coerce").dropna()
            rating_by_type.append({
                "type": str(content_type), "rated_titles": int(values.count()),
                "mean_imdb": round(float(values.mean()), 2) if values.notna().any() else None,
                "median_imdb": round(float(values.median()), 2) if values.notna().any() else None,
            })
        genre_counts: Counter[str] = Counter()
        for value in frame.get("Genre", pd.Series(dtype="object")).dropna():
            genre_counts.update(self.dataset._split_values(value))
        missing = frame[self.dataset.columns].isna().sum().sort_values(ascending=False)
        metadata_gaps = [
            {"field": str(name), "missing_count": int(count), "missing_pct": round(float(count / total * 100), 1) if total else 0}
            for name, count in missing.head(5).items() if int(count) > 0
        ]
        return {
            "total_titles": total,
            "format_mix": [{"type": str(name), "count": int(count), "share_pct": round(float(count / total * 100), 1) if total else 0} for name, count in type_counts.items()],
            "average_imdb": round(float(ratings.mean()), 2) if ratings.notna().any() else None,
            "rated_titles": int(ratings.notna().sum()),
            "rating_by_format": rating_by_type,
            "top_genres": [{"genre": name, "tag_appearances": int(count)} for name, count in genre_counts.most_common(5)],
            "metadata_gaps": metadata_gaps,
            "interpretation_note": "Descriptive statistics from this supplied catalog snapshot. Multi-value tags can count one title more than once; no viewing, engagement or revenue metrics are present.",
        }

    def release_forecast(self, horizon: int = 3) -> dict[str, Any]:
        """Return a conservative, backtested release-year trend projection.

        Incomplete tail years are removed using a documented coverage rule.
        Candidate forecasts are evaluated with expanding-window holdout MAE
        against a last-observation baseline. No forecast is returned unless a
        candidate beats that baseline by at least 10 percent.
        """
        years = pd.to_numeric(self.dataset.frame.get("_release_year"), errors="coerce").dropna()
        if len(years) < 30:
            return {"status": "insufficient_data", "message": "Not enough valid release-year observations to assess a forecast.", "forecast": [], "validation": None}
        counts = years.astype(int).value_counts().sort_index()
        counts = counts.loc[(counts.index >= 1900) & (counts.index <= pd.Timestamp.now().year)]
        if len(counts) < 10:
            return {"status": "insufficient_data", "message": "Fewer than 10 release years are represented; forecasting is withheld.", "forecast": [], "validation": None}

        # Remove low-volume tail years that are likely partial coverage or source artifacts.
        complete = counts.copy()
        trimmed_years: list[int] = []
        while len(complete) >= 8:
            tail_year = int(complete.index[-1])
            prior = complete.iloc[-4:-1]
            if len(prior) < 3:
                break
            threshold = float(prior.median()) * 0.20
            if float(complete.iloc[-1]) >= threshold:
                break
            trimmed_years.append(tail_year)
            complete = complete.iloc[:-1]
        if len(complete) < 10:
            return {"status": "insufficient_data", "message": "After removing low-coverage tail years, fewer than 10 usable release years remain.", "forecast": [], "validation": None, "excluded_tail_years": trimmed_years}

        first_year, last_year = int(complete.index.min()), int(complete.index.max())
        series = complete.reindex(range(first_year, last_year + 1), fill_value=0).astype(float)
        values = series.to_numpy()
        # Expanding-window validation over up to the most recent five complete years.
        holdout = min(5, max(3, len(values) // 6))
        start = len(values) - holdout
        actuals: list[float] = []
        naive_predictions: list[float] = []
        moving_predictions: list[float] = []
        for position in range(start, len(values)):
            history = values[:position]
            actuals.append(float(values[position]))
            naive_predictions.append(float(history[-1]))
            moving_predictions.append(float(history[-min(3, len(history)):].mean()))
        actual = pd.Series(actuals, dtype="float64")
        naive_mae = float((actual - pd.Series(naive_predictions)).abs().mean())
        moving_mae = float((actual - pd.Series(moving_predictions)).abs().mean())
        best_name, best_mae = ("three_year_moving_average", moving_mae) if moving_mae < naive_mae else ("last_observation", naive_mae)
        improvement = 0.0 if naive_mae == 0 else (naive_mae - best_mae) / naive_mae
        validation = {
            "method": best_name,
            "holdout_years": [int(year) for year in series.index[start:]],
            "mae": round(best_mae, 2),
            "naive_baseline_mae": round(naive_mae, 2),
            "improvement_vs_naive": round(improvement * 100, 1),
        }
        if best_name == "last_observation" or improvement < 0.10:
            return {
                "status": "withheld_unreliable",
                "message": "A candidate model did not beat the last-year baseline by the required 10% in expanding-window validation. No future values are shown.",
                "forecast": [], "validation": validation,
                "training_period": {"from": first_year, "through": last_year},
                "excluded_tail_years": trimmed_years,
                "scope": "Catalog title release-year counts only; not Netflix viewing, popularity, demand or engagement.",
            }

        # The selected moving-average model is only available if it passes validation.
        base = float(values[-min(3, len(values)):].mean())
        residuals = actual.to_numpy() - np.asarray(moving_predictions)
        margin = float(pd.Series(residuals).abs().quantile(0.9)) if len(residuals) else 0.0
        forecast = []
        for step in range(1, min(5, max(1, int(horizon))) + 1):
            center = max(0.0, base)
            forecast.append({"year": last_year + step, "estimate": round(center), "lower": max(0, round(center - margin)), "upper": round(center + margin)})
        return {
            "status": "validated",
            "message": "Experimental catalog release-year projection passed the documented holdout threshold.",
            "forecast": forecast, "validation": validation,
            "training_period": {"from": first_year, "through": last_year},
            "excluded_tail_years": trimmed_years,
            "scope": "Catalog title release-year counts only; not Netflix viewing, popularity, demand or engagement.",
        }

"""Dataset loading, validation, filtering, and serialization."""
from __future__ import annotations

import logging
import math
from pathlib import Path
from typing import Any

import pandas as pd


logger = logging.getLogger(__name__)

REQUIRED_COLUMNS = ("Title", "Series or Movie")
OPTIONAL_COLUMNS = (
    "Genre", "Tags", "Languages", "Country", "Runtime", "Director",
    "Writer", "Actors", "IMDb Score", "Rotten Tomatoes Score",
    "Metacritic Score", "IMDb Votes", "Release Date", "Netflix Release Date",
    "Summary", "Netflix Link", "IMDb Link", "Image", "Poster", "TMDb Trailer",
)


class DatasetLoadError(RuntimeError):
    """Raised when the source CSV cannot be loaded or validated."""


def _clean_cell(value: Any) -> Any:
    if pd.isna(value):
        return None
    if isinstance(value, str):
        cleaned = value.strip()
        return cleaned if cleaned else None
    if hasattr(value, "item"):
        try:
            return value.item()
        except (ValueError, AttributeError):
            pass
    return value


def _safe_year(value: Any) -> int | None:
    if value is None or pd.isna(value):
        return None
    try:
        year = int(value)
        return year if 1800 <= year <= 2100 else None
    except (TypeError, ValueError, OverflowError):
        return None


class DatasetService:
    """A normalized in-memory view of the source CSV.

    The original CSV is never modified. Stable integer IDs are assigned after
    exact duplicate rows are removed.
    """

    def __init__(self, frame: pd.DataFrame, source_path: str = ""):
        if frame.empty:
            raise DatasetLoadError("The Netflix CSV contains no content records.")

        missing_required = [col for col in REQUIRED_COLUMNS if col not in frame.columns]
        if missing_required:
            raise DatasetLoadError(
                "The dataset is missing required column(s): " + ", ".join(missing_required)
            )

        self.source_path = source_path
        clean = frame.copy()
        clean.columns = [str(column).strip() for column in clean.columns]
        original_row_count = len(clean)
        clean = clean.drop_duplicates().reset_index(drop=True)
        self.exact_duplicates_removed = original_row_count - len(clean)

        # Normalize whitespace-only cells without filling missing metadata with fake values.
        for column in clean.select_dtypes(include=["object"]).columns:
            clean[column] = clean[column].map(
                lambda value: value.strip() if isinstance(value, str) else value
            )
            clean[column] = clean[column].replace("", pd.NA)

        clean["Title"] = clean["Title"].astype("string").str.strip()
        clean = clean[clean["Title"].notna() & clean["Title"].ne("")].reset_index(drop=True)
        clean["content_id"] = range(1, len(clean) + 1)

        if "Series or Movie" in clean.columns:
            clean["Series or Movie"] = (
                clean["Series or Movie"].astype("string").str.strip().str.title()
            )

        # Keep a numeric working copy for ratings; never overwrite source values.
        if "IMDb Score" in clean.columns:
            clean["_imdb_numeric"] = pd.to_numeric(clean["IMDb Score"], errors="coerce")
        else:
            clean["_imdb_numeric"] = pd.NA

        if "IMDb Votes" in clean.columns:
            clean["_votes_numeric"] = pd.to_numeric(clean["IMDb Votes"], errors="coerce")
        else:
            clean["_votes_numeric"] = pd.NA

        if "Release Date" in clean.columns:
            # Source examples use d-MMM-yy. Day-first parsing is appropriate for this dataset.
            release_dates = pd.to_datetime(
                clean["Release Date"], errors="coerce", dayfirst=True, format="mixed"
            )
            release_years = release_dates.dt.year
            # This source uses two-digit years (for example, 31-Oct-49). dateutil
            # interprets 49 as 2049; the source catalog is historical, so map
            # implausible future two-digit dates back one century.
            current_year = pd.Timestamp.now().year
            release_years = release_years.where(release_years <= current_year, release_years - 100)
            clean["_release_year"] = release_years
        else:
            clean["_release_year"] = pd.NA

        if "Netflix Release Date" in clean.columns:
            clean["_netflix_added_date"] = pd.to_datetime(
                clean["Netflix Release Date"], errors="coerce", dayfirst=False, format="mixed"
            )
        else:
            clean["_netflix_added_date"] = pd.NaT

        self.frame = clean
        self.available_columns = set(clean.columns)
        logger.info("Dataset normalized: %d rows, %d columns", len(clean), len(clean.columns))

    @classmethod
    def from_csv(cls, path: str | Path) -> "DatasetService":
        csv_path = Path(path)
        if not csv_path.exists():
            raise DatasetLoadError(
                f"Dataset file was not found at: {csv_path}. "
                "Place 'Netflix dataset.csv' inside the data folder or set DATASET_PATH."
            )
        errors: list[str] = []
        for encoding in ("utf-8-sig", "utf-8", "ISO-8859-1"):
            try:
                frame = pd.read_csv(csv_path, encoding=encoding, low_memory=False)
                logger.info("Read dataset using %s encoding", encoding)
                return cls(frame, str(csv_path))
            except UnicodeDecodeError as exc:
                errors.append(f"{encoding}: {exc}")
            except pd.errors.ParserError as exc:
                raise DatasetLoadError(f"The CSV could not be parsed: {exc}") from exc
            except OSError as exc:
                raise DatasetLoadError(f"The CSV could not be opened: {exc}") from exc
        raise DatasetLoadError("Unable to decode the CSV. Tried: " + "; ".join(errors))

    @property
    def columns(self) -> list[str]:
        return [
            str(column) for column in self.frame.columns
            if not str(column).startswith("_") and str(column) != "content_id"
        ]

    def has(self, column: str) -> bool:
        return column in self.frame.columns

    def _series(self, column: str) -> pd.Series:
        if self.has(column):
            return self.frame[column]
        return pd.Series(pd.NA, index=self.frame.index, dtype="object")

    @staticmethod
    def _split_values(value: Any) -> list[str]:
        if value is None or pd.isna(value):
            return []
        return [part.strip() for part in str(value).replace(";", ",").split(",") if part.strip()]

    def _matches_filter(self, frame: pd.DataFrame, column: str, value: str) -> pd.Series:
        if not value or column not in frame.columns:
            return pd.Series(True, index=frame.index)
        needle = value.strip().casefold()
        return frame[column].fillna("").astype(str).str.casefold().str.contains(
            needle, regex=False, na=False
        )

    def filter_frame(self, params: dict[str, Any]) -> pd.DataFrame:
        result = self.frame
        query = str(params.get("q") or params.get("query") or "").strip()
        if query:
            searchable = [
                "Title", "Director", "Actors", "Genre", "Country", "Summary",
                "Tags", "Writer", "Languages",
            ]
            available = [column for column in searchable if column in result.columns]
            mask = pd.Series(False, index=result.index)
            for column in available:
                mask |= result[column].fillna("").astype(str).str.contains(
                    query, case=False, regex=False, na=False
                )
            result = result[mask]

        field_filters = {
            "genre": "Genre",
            "country": "Country",
            "director": "Director",
            "cast": "Actors",
            "view_rating": "View Rating",
        }
        for param, column in field_filters.items():
            value = str(params.get(param) or "").strip()
            if value and column in result.columns:
                if param == "view_rating":
                    result = result[result[column].fillna("").astype(str).str.casefold().eq(value.casefold())]
                else:
                    result = result[self._matches_filter(result, column, value)]

        content_type = str(params.get("type") or "").strip().casefold()
        if content_type and content_type not in {"all", "any"} and "Series or Movie" in result.columns:
            result = result[
                result["Series or Movie"].fillna("").astype(str).str.casefold().eq(content_type)
            ]

        year = str(params.get("year") or "").strip()
        if year and "_release_year" in result.columns:
            numeric_year = pd.to_numeric(year, errors="coerce")
            if pd.notna(numeric_year):
                result = result[pd.to_numeric(result["_release_year"], errors="coerce").eq(int(numeric_year))]

        added_year = str(params.get("added_year") or "").strip()
        if added_year and "_netflix_added_date" in result.columns:
            numeric_added_year = pd.to_numeric(added_year, errors="coerce")
            if pd.notna(numeric_added_year):
                result = result[result["_netflix_added_date"].dt.year.eq(int(numeric_added_year))]

        min_rating = str(params.get("min_rating") or "").strip()
        max_rating = str(params.get("max_rating") or "").strip()
        if "_imdb_numeric" in result.columns:
            ratings = pd.to_numeric(result["_imdb_numeric"], errors="coerce")
            if min_rating:
                number = pd.to_numeric(min_rating, errors="coerce")
                if pd.notna(number):
                    result = result[ratings >= float(number)]
                    ratings = pd.to_numeric(result["_imdb_numeric"], errors="coerce")
            if max_rating:
                number = pd.to_numeric(max_rating, errors="coerce")
                if pd.notna(number):
                    result = result[ratings <= float(number)]

        runtime = str(params.get("runtime") or "").strip()
        if runtime and "Runtime" in result.columns:
            result = result[self._matches_filter(result, "Runtime", runtime)]

        sort = str(params.get("sort") or "title").strip().casefold()
        if sort == "title":
            result = result.sort_values("Title", key=lambda col: col.fillna("").astype(str).str.casefold())
        elif sort in {"year", "release_year"} and "_release_year" in result.columns:
            result = result.sort_values("_release_year", ascending=False, na_position="last")
        elif sort in {"latest", "added", "netflix_date"} and "_netflix_added_date" in result.columns:
            result = result.sort_values("_netflix_added_date", ascending=False, na_position="last")
        elif sort == "rating" and "_imdb_numeric" in result.columns:
            result = result.sort_values("_imdb_numeric", ascending=False, na_position="last")
        elif sort == "votes" and "_votes_numeric" in result.columns:
            result = result.sort_values("_votes_numeric", ascending=False, na_position="last")
        else:
            result = result.sort_values("Title", key=lambda col: col.fillna("").astype(str).str.casefold())
        return result

    def list_content(self, params: dict[str, Any] | None = None, page: int = 1, per_page: int = 24) -> dict[str, Any]:
        params = params or {}
        page = max(1, int(page))
        per_page = min(100, max(1, int(per_page)))
        filtered = self.filter_frame(params)
        total = int(len(filtered))
        pages = max(1, math.ceil(total / per_page))
        page = min(page, pages)
        start = (page - 1) * per_page
        selected = filtered.iloc[start:start + per_page]
        return {
            "items": [self.to_record(row) for _, row in selected.iterrows()],
            "total": total,
            "page": page,
            "per_page": per_page,
            "pages": pages,
        }

    def get_record(self, content_id: int) -> dict[str, Any] | None:
        matches = self.frame[self.frame["content_id"] == int(content_id)]
        if matches.empty:
            return None
        return self.to_record(matches.iloc[0])

    def get_records(self, content_ids: list[int]) -> list[dict[str, Any]]:
        """Return existing records in the exact order requested, ignoring invalid IDs."""
        if not content_ids:
            return []
        indexed = self.frame.set_index("content_id", drop=False)
        records = []
        for content_id in content_ids:
            try:
                numeric_id = int(content_id)
                if numeric_id in indexed.index:
                    records.append(self.to_record(indexed.loc[numeric_id]))
            except (TypeError, ValueError, KeyError):
                continue
        return records

    def get_row(self, content_id: int) -> pd.Series | None:
        matches = self.frame[self.frame["content_id"] == int(content_id)]
        return None if matches.empty else matches.iloc[0]

    def to_record(self, row: pd.Series) -> dict[str, Any]:
        record: dict[str, Any] = {}
        for column in self.columns:
            value = _clean_cell(row[column]) if column in row.index else None
            if column == "IMDb Score" or column.endswith("Score") or column == "IMDb Votes":
                try:
                    value = float(value) if value is not None else None
                    if value is not None and not math.isfinite(value):
                        value = None
                except (TypeError, ValueError):
                    pass
            record[column] = value
        record["content_id"] = int(row["content_id"])
        record["Release Year"] = _safe_year(row.get("_release_year"))
        return record

    def stats(self, frame: pd.DataFrame | None = None) -> dict[str, Any]:
        """Calculate catalog KPIs for the full dataset or a filtered frame."""
        frame = self.frame if frame is None else frame
        total = len(frame)
        types = frame.get("Series or Movie", pd.Series(dtype="object")).fillna("").astype(str).str.casefold()
        genre_values: set[str] = set()
        country_values: set[str] = set()
        for value in frame["Genre"].dropna() if "Genre" in frame.columns else []:
            genre_values.update(self._split_values(value))
        for value in frame["Country"].dropna() if "Country" in frame.columns else []:
            country_values.update(self._split_values(value))
        genre_count = len(genre_values)
        country_count = len(country_values)
        rating = pd.to_numeric(frame.get("_imdb_numeric", pd.Series(index=frame.index, dtype="float64")), errors="coerce")
        avg_rating = rating.mean()
        return {
            "total_titles": int(total),
            "movies": int(types.eq("movie").sum()),
            "tv_shows": int(types.isin(["series", "tv show", "tv shows"]).sum()),
            "total_genres": genre_count,
            "total_countries": country_count,
            "average_imdb_score": round(float(avg_rating), 2) if pd.notna(avg_rating) else None,
            "rated_titles": int(rating.notna().sum()),
            "dataset_columns": self.columns,
            "exact_duplicate_rows_removed": int(self.exact_duplicates_removed),
        }

    def unique_values(self, column: str) -> list[str]:
        if not self.has(column):
            return []
        values: set[str] = set()
        for value in self.frame[column].dropna():
            values.update(self._split_values(value))
        return sorted(values, key=str.casefold)

    def filter_options(self) -> dict[str, list[str]]:
        return {
            "genres": self.unique_values("Genre"),
            "countries": self.unique_values("Country"),
            "types": sorted(
                self.frame["Series or Movie"].dropna().astype(str).unique().tolist(),
                key=str.casefold,
            ) if self.has("Series or Movie") else [],
            "years": sorted(
                int(year) for year in pd.to_numeric(self.frame["_release_year"], errors="coerce").dropna().unique()
            ) if self.has("_release_year") else [],
            "runtimes": sorted(self.unique_values("Runtime"), key=str.casefold),
            "view_ratings": sorted(self.unique_values("View Rating"), key=str.casefold),
            "added_years": sorted(
                int(year) for year in pd.to_datetime(self.frame["_netflix_added_date"], errors="coerce").dt.year.dropna().unique()
            ) if "_netflix_added_date" in self.frame.columns else [],
        }

    def latest_added(self, limit: int = 12) -> list[dict[str, Any]]:
        if "_netflix_added_date" not in self.frame.columns:
            return []
        frame = self.frame[self.frame["_netflix_added_date"].notna()].sort_values(
            "_netflix_added_date", ascending=False
        ).head(limit)
        return [self.to_record(row) for _, row in frame.iterrows()]

    def highest_rated(
        self,
        limit: int = 12,
        min_votes: float = 0,
        content_type: str | None = None,
    ) -> list[dict[str, Any]]:
        frame = self.frame.copy()
        frame = frame[pd.to_numeric(frame["_imdb_numeric"], errors="coerce").notna()]
        if content_type and "Series or Movie" in frame.columns:
            frame = frame[
                frame["Series or Movie"].fillna("").astype(str).str.casefold().eq(content_type.casefold())
            ]
        if "_votes_numeric" in frame.columns and min_votes:
            frame = frame[pd.to_numeric(frame["_votes_numeric"], errors="coerce").fillna(0) >= min_votes]
        frame = frame.sort_values(
            ["_imdb_numeric", "_votes_numeric"], ascending=[False, False], na_position="last"
        ).head(limit)
        return [self.to_record(row) for _, row in frame.iterrows()]

    def featured(self) -> dict[str, Any] | None:
        picks = self.highest_rated(limit=1)
        return picks[0] if picks else (self.get_record(1) if len(self.frame) else None)

    def search_suggestions(self, query: str, limit: int = 8) -> list[dict[str, Any]]:
        if not query.strip():
            return []
        matches = self.frame[self.frame["Title"].fillna("").astype(str).str.contains(
            query.strip(), case=False, regex=False, na=False
        )].head(limit)
        return [
            {
                "content_id": int(row["content_id"]),
                "title": str(row["Title"]),
                "type": str(row.get("Series or Movie") or ""),
                "year": _safe_year(row.get("_release_year")),
            }
            for _, row in matches.iterrows()
        ]

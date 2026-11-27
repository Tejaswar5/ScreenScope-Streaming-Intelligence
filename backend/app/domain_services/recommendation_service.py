"""Content-based recommendation engine using TF-IDF and cosine similarity."""
from __future__ import annotations

import math
import re
from functools import lru_cache
from typing import Any

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .data_service import DatasetService


def _text(value: Any) -> str:
    if value is None or pd.isna(value):
        return ""
    return re.sub(r"\s+", " ", str(value)).strip()


def _parts(value: Any) -> set[str]:
    return {
        part.strip().casefold()
        for part in _text(value).replace(";", ",").split(",")
        if part.strip()
    }


class RecommendationService:
    """Builds features once, then scores only the requested content row."""

    FEATURE_WEIGHTS = {
        "Title": 1,
        "Genre": 3,
        "Tags": 2,
        "Director": 2,
        "Actors": 2,
        "Summary": 2,
        "Writer": 1,
        "Country": 1,
        "Languages": 1,
        "Series or Movie": 1,
    }

    def __init__(self, dataset: DatasetService):
        self.dataset = dataset
        self.vectorizer = TfidfVectorizer(
            stop_words="english",
            ngram_range=(1, 2),
            min_df=1,
            max_features=100_000,
            sublinear_tf=True,
            strip_accents="unicode",
        )
        self.feature_documents = self._build_documents()
        self.matrix = self.vectorizer.fit_transform(self.feature_documents)

    def _build_documents(self) -> list[str]:
        frame = self.dataset.frame
        documents: list[str] = []
        for _, row in frame.iterrows():
            tokens: list[str] = []
            for column, weight in self.FEATURE_WEIGHTS.items():
                if column not in frame.columns:
                    continue
                value = _text(row.get(column))
                if value:
                    tokens.extend([f"{column.lower()} {value}"] * weight)
            documents.append(" ".join(tokens))
        return documents

    @lru_cache(maxsize=512)
    def _ranked_indices(self, content_id: int, limit: int) -> tuple[tuple[int, float], ...]:
        row_positions = self.dataset.frame.index[
            self.dataset.frame["content_id"].eq(int(content_id))
        ].tolist()
        if not row_positions:
            return tuple()
        position = row_positions[0]
        scores = cosine_similarity(self.matrix[position], self.matrix).ravel()
        ranked = sorted(
            (
                (int(index), float(score))
                for index, score in enumerate(scores)
                if index != position and score > 0
            ),
            key=lambda item: item[1],
            reverse=True,
        )
        # Avoid duplicate title recommendations while keeping the strongest match.
        source_title = _text(self.dataset.frame.iloc[position].get("Title")).casefold()
        seen = {source_title}
        unique: list[tuple[int, float]] = []
        for index, score in ranked:
            title = _text(self.dataset.frame.iloc[index].get("Title")).casefold()
            if title in seen:
                continue
            seen.add(title)
            unique.append((index, score))
            if len(unique) >= limit:
                break
        return tuple(unique)

    def _reasons(self, source: pd.Series, candidate: pd.Series, score: float) -> list[str]:
        reasons: list[str] = []
        shared_genres = _parts(source.get("Genre")) & _parts(candidate.get("Genre"))
        if shared_genres:
            reasons.append("Shared genre: " + ", ".join(sorted(shared_genres)[:2]).title())

        source_director = _text(source.get("Director")).casefold()
        candidate_director = _text(candidate.get("Director")).casefold()
        if source_director and source_director != "nan" and source_director == candidate_director:
            reasons.append("Same director")

        source_cast = _parts(source.get("Actors"))
        candidate_cast = _parts(candidate.get("Actors"))
        if source_cast & candidate_cast:
            reasons.append("Shared cast")

        source_writer = _text(source.get("Writer")).casefold()
        candidate_writer = _text(candidate.get("Writer")).casefold()
        if source_writer and source_writer not in {"nan", "none"} and source_writer == candidate_writer:
            reasons.append("Same writer")

        source_country = _parts(source.get("Country"))
        if source_country & _parts(candidate.get("Country")):
            reasons.append("Shared country")

        shared_tags = _parts(source.get("Tags")) & _parts(candidate.get("Tags"))
        if shared_tags:
            reasons.append("Shared tags: " + ", ".join(sorted(shared_tags)[:2]).title())

        summary_tokens = lambda value: {
            token for token in re.findall(r"[a-z0-9]{3,}", _text(value).casefold())
            if token not in self.vectorizer.get_stop_words()
        }
        shared_summary_terms = summary_tokens(source.get("Summary")) & summary_tokens(candidate.get("Summary"))
        if len(shared_summary_terms) >= 2:
            reasons.append("Overlapping summary terms")
        if not reasons and score > 0:
            reasons.append("Overlapping indexed metadata terms")
        return reasons


    def semantic_search(
        self,
        query: str,
        filters: dict[str, Any] | None = None,
        page: int = 1,
        per_page: int = 24,
    ) -> dict[str, Any]:
        """Rank catalog records by TF-IDF relevance across indexed metadata.

        This is lexical semantic-style retrieval (not an embedding model). It
        supports natural multi-word queries over title, genre, tags, summary,
        cast, crew, language and country fields.
        """
        query = re.sub(r"\s+", " ", str(query or "")).strip()
        if len(query) < 2:
            return {"items": [], "total": 0, "page": 1, "per_page": per_page, "pages": 1}
        page = max(1, int(page))
        per_page = min(100, max(1, int(per_page)))
        query_vector = self.vectorizer.transform([query])
        if query_vector.nnz == 0:
            return {"items": [], "total": 0, "page": 1, "per_page": per_page, "pages": 1}

        allowed = self.dataset.filter_frame({k: v for k, v in (filters or {}).items() if k not in {"q", "query", "page", "per_page", "sort"}})
        allowed_indices = set(int(index) for index in allowed.index)
        if not allowed_indices:
            return {"items": [], "total": 0, "page": 1, "per_page": per_page, "pages": 1}
        scores = cosine_similarity(query_vector, self.matrix).ravel()
        ranked = [(int(i), float(scores[i])) for i in allowed_indices if scores[i] > 0]
        ranked.sort(key=lambda row: (-row[1], int(self.dataset.frame.iloc[row[0]]["content_id"])))

        # Collapse repeated titles to the highest scoring source record.
        seen: set[str] = set()
        unique: list[tuple[int, float]] = []
        for index, score in ranked:
            title = _text(self.dataset.frame.iloc[index].get("Title")).casefold()
            if title in seen:
                continue
            seen.add(title)
            unique.append((index, score))
        total = len(unique)
        pages = max(1, math.ceil(total / per_page))
        start = (min(page, pages) - 1) * per_page
        items = []
        for index, score in unique[start:start + per_page]:
            record = self.dataset.to_record(self.dataset.frame.iloc[index])
            record["semantic_score"] = round(score * 100, 1)
            record["semantic_match_note"] = "Ranked by TF-IDF relevance across catalog metadata; not an AI-generated meaning score."
            items.append(record)
        return {"items": items, "total": total, "page": min(page, pages), "per_page": per_page, "pages": pages}

    def recommend_for_preferences(
        self,
        genres: list[str] | None = None,
        content_types: list[str] | None = None,
        limit: int = 12,
    ) -> list[dict[str, Any]]:
        """Rank catalog titles from explicitly selected metadata preferences.

        This is preference matching, not a learned user profile or a probability
        that a person will enjoy a title.
        """
        selected_genres = {value.strip().casefold() for value in (genres or []) if value.strip()}
        selected_types = {value.strip().casefold() for value in (content_types or []) if value.strip()}
        frame = self.dataset.frame.copy()
        if selected_types and "Series or Movie" in frame.columns:
            frame = frame[frame["Series or Movie"].fillna("").astype(str).str.casefold().isin(selected_types)]

        if not frame.empty:
            rating = pd.to_numeric(frame.get("_imdb_numeric"), errors="coerce").fillna(0).clip(0, 10)
            votes = pd.to_numeric(frame.get("_votes_numeric"), errors="coerce").fillna(0)
            vote_log = votes.map(lambda value: min(1.0, math.log10(value + 1) / 6.0))
            rating_quality = (rating / 10.0 * 0.8) + (vote_log * 0.2)
            scores: list[float] = []
            reason_rows: list[list[str]] = []
            for _, row in frame.iterrows():
                available_genres = _parts(row.get("Genre"))
                matches = selected_genres & available_genres
                overlap = (len(matches) / len(selected_genres)) if selected_genres else 0.0
                quality = float(rating_quality.loc[row.name])
                score = (0.8 * overlap + 0.2 * quality) if selected_genres else quality
                scores.append(score)
                reasons = []
                if matches:
                    reasons.append("Selected genres: " + ", ".join(sorted(matches)).title())
                if selected_types and _text(row.get("Series or Movie")).casefold() in selected_types:
                    reasons.append("Matches selected content type")
                imdb = row.get("_imdb_numeric")
                if pd.notna(imdb):
                    reasons.append("IMDb score: %.1f" % float(imdb))
                reason_rows.append(reasons or ["Catalog match based on available metadata"])
            frame = frame.assign(_preference_score=scores, _preference_reasons=reason_rows)
            frame = frame.sort_values(
                ["_preference_score", "_imdb_numeric", "_votes_numeric"],
                ascending=[False, False, False], na_position="last",
            )

        results = []
        seen_titles: set[str] = set()
        for _, row in frame.iterrows():
            title_key = _text(row.get("Title")).casefold()
            if not title_key or title_key in seen_titles:
                continue
            seen_titles.add(title_key)
            record = self.dataset.to_record(row)
            record["preference_match_score"] = round(float(row.get("_preference_score", 0)) * 100, 1)
            record["preference_reasons"] = row.get("_preference_reasons", [])
            results.append(record)
            if len(results) >= min(30, max(1, int(limit))):
                break
        return results

    def recommend(self, content_id: int, limit: int = 8) -> list[dict[str, Any]] | None:
        source = self.dataset.get_row(content_id)
        if source is None:
            return None
        limit = min(30, max(1, int(limit)))
        results: list[dict[str, Any]] = []
        for index, score in self._ranked_indices(int(content_id), limit):
            candidate = self.dataset.frame.iloc[index]
            record = self.dataset.to_record(candidate)
            record["similarity_score"] = round(score * 100, 1)
            record["recommendation_reasons"] = self._reasons(source, candidate, score)
            results.append(record)
        return results

"""Load the supplied Netflix CSV into a local SQLite analytics database."""
from __future__ import annotations
import argparse
import re
import sqlite3
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = ROOT / "data" / "Netflix dataset.csv"
DEFAULT_DB = ROOT / "analytics" / "output" / "streamiq_analytics.sqlite3"

def slug(value: str) -> str:
    value = re.sub(r"[^a-zA-Z0-9]+", "_", value.strip()).strip("_").lower()
    return value

def load(source: Path, database: Path) -> int:
    if not source.exists():
        raise FileNotFoundError(f"Dataset not found: {source}")
    frame = None
    errors = []
    for encoding in ("utf-8-sig", "utf-8", "ISO-8859-1"):
        try:
            frame = pd.read_csv(source, encoding=encoding, low_memory=False)
            break
        except UnicodeDecodeError as exc:
            errors.append(str(exc))
    if frame is None:
        raise RuntimeError("Could not decode CSV: " + "; ".join(errors))
    # Normalize both mixed date columns to ISO-8601 strings for portable SQLite date queries.
    release = pd.to_datetime(frame.get("Release Date"), errors="coerce", dayfirst=True, format="mixed")
    future_mask = release.dt.year > pd.Timestamp.now().year
    if future_mask.any():
        release.loc[future_mask] = release.loc[future_mask].map(lambda value: value - pd.DateOffset(years=100))
    if "Release Date" in frame.columns:
        frame["Release Date"] = release.dt.strftime("%Y-%m-%d")
    added = pd.to_datetime(frame.get("Netflix Release Date"), errors="coerce", dayfirst=False, format="mixed")
    if "Netflix Release Date" in frame.columns:
        frame["Netflix Release Date"] = added.dt.strftime("%Y-%m-%d")
    frame.columns = [slug(str(column)) for column in frame.columns]
    frame = frame.drop_duplicates().reset_index(drop=True)
    frame.insert(0, "content_id", range(1, len(frame) + 1))
    if "title" not in frame or "series_or_movie" not in frame:
        raise ValueError("CSV requires Title and Series or Movie columns.")
    database.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(database) as connection:
        connection.execute("DROP TABLE IF EXISTS netflix_titles")
        schema = (ROOT / "analytics" / "sql" / "schema.sql").read_text(encoding="utf-8")
        connection.executescript(schema)
        frame.to_sql("netflix_titles", connection, if_exists="append", index=False)
        connection.execute("CREATE INDEX IF NOT EXISTS idx_netflix_titles_type ON netflix_titles(series_or_movie)")
        connection.execute("CREATE INDEX IF NOT EXISTS idx_netflix_titles_imdb_score ON netflix_titles(imdb_score)")
        connection.execute("CREATE INDEX IF NOT EXISTS idx_netflix_titles_title ON netflix_titles(title COLLATE NOCASE)")
    return len(frame)

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--database", type=Path, default=DEFAULT_DB)
    args = parser.parse_args()
    count = load(args.source, args.database)
    print(f"Loaded {count:,} records into {args.database}")

if __name__ == "__main__":
    main()

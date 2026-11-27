-- SQLite-compatible analytical schema for the supplied Netflix catalog snapshot.
-- Use analytics/load_sqlite.py to populate this table safely from the source CSV.
CREATE TABLE IF NOT EXISTS netflix_titles (
    content_id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    genre TEXT,
    tags TEXT,
    languages TEXT,
    series_or_movie TEXT,
    hidden_gem_score REAL,
    country TEXT,
    runtime TEXT,
    director TEXT,
    writer TEXT,
    actors TEXT,
    view_rating TEXT,
    imdb_score REAL,
    rotten_tomatoes_score REAL,
    metacritic_score REAL,
    awards_received REAL,
    awards_nominated_for REAL,
    boxoffice TEXT,
    release_date TEXT,
    netflix_release_date TEXT,
    production_house TEXT,
    netflix_link TEXT,
    imdb_link TEXT,
    summary TEXT,
    imdb_votes REAL,
    image TEXT,
    poster TEXT,
    tmdb_trailer TEXT,
    trailer_site TEXT
);
CREATE INDEX IF NOT EXISTS idx_netflix_titles_type ON netflix_titles(series_or_movie);
CREATE INDEX IF NOT EXISTS idx_netflix_titles_imdb_score ON netflix_titles(imdb_score);
CREATE INDEX IF NOT EXISTS idx_netflix_titles_release_date ON netflix_titles(release_date);
CREATE INDEX IF NOT EXISTS idx_netflix_titles_added_date ON netflix_titles(netflix_release_date);
CREATE INDEX IF NOT EXISTS idx_netflix_titles_title ON netflix_titles(title COLLATE NOCASE);

-- ScreenScope SQL analytics cookbook (SQLite 3.25+; run after load_sqlite.py).
-- Genre and country are comma-separated multi-value fields: counts below are tag appearances.

-- 01. Catalog size and movie/series mix.
SELECT series_or_movie AS content_type, COUNT(*) AS title_count,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS catalog_share_pct
FROM netflix_titles
GROUP BY series_or_movie
ORDER BY title_count DESC;

-- 02. Release-year trend (raw dates are day-MMM-YY / mixed source strings).
SELECT CAST(strftime('%Y', date(release_date)) AS INTEGER) AS release_year,
       COUNT(*) AS title_count
FROM netflix_titles
WHERE date(release_date) IS NOT NULL
GROUP BY release_year ORDER BY release_year;

-- 03. Netflix catalog additions by calendar year.
SELECT CAST(strftime('%Y', date(netflix_release_date)) AS INTEGER) AS added_year,
       COUNT(*) AS titles_added
FROM netflix_titles
WHERE date(netflix_release_date) IS NOT NULL
GROUP BY added_year ORDER BY added_year;

-- 04. Top genre tags (split comma-separated values).
WITH RECURSIVE split(content_id, rest, genre) AS (
  SELECT content_id, COALESCE(genre, '') || ',', '' FROM netflix_titles
  UNION ALL
  SELECT content_id, substr(rest, instr(rest, ',') + 1), trim(substr(rest, 1, instr(rest, ',') - 1))
  FROM split WHERE rest <> ''
)
SELECT genre, COUNT(DISTINCT content_id) AS title_count
FROM split WHERE genre <> '' GROUP BY genre ORDER BY title_count DESC LIMIT 15;

-- 05. Top country tags (multi-country titles count once per country).
WITH RECURSIVE split(content_id, rest, country_name) AS (
  SELECT content_id, COALESCE(country, '') || ',', '' FROM netflix_titles
  UNION ALL
  SELECT content_id, substr(rest, instr(rest, ',') + 1), trim(substr(rest, 1, instr(rest, ',') - 1))
  FROM split WHERE rest <> ''
)
SELECT country_name, COUNT(DISTINCT content_id) AS title_count
FROM split WHERE country_name <> '' GROUP BY country_name ORDER BY title_count DESC LIMIT 15;

-- 06. IMDb rating summary by content type (mean; calculate median in Python/EDA notebook).
SELECT series_or_movie, COUNT(imdb_score) AS rated_titles,
       ROUND(AVG(imdb_score), 2) AS mean_imdb,
       ROUND(MIN(imdb_score), 2) AS minimum_imdb,
       ROUND(MAX(imdb_score), 2) AS maximum_imdb
FROM netflix_titles GROUP BY series_or_movie;

-- 07. Highly rated titles with at least 1,000 IMDb votes.
SELECT title, series_or_movie, imdb_score, imdb_votes
FROM netflix_titles
WHERE imdb_score IS NOT NULL AND COALESCE(imdb_votes, 0) >= 1000
ORDER BY imdb_score DESC, imdb_votes DESC LIMIT 25;

-- 08. IMDb score distribution using CASE buckets.
SELECT CASE WHEN imdb_score < 2 THEN '0–1.9' WHEN imdb_score < 4 THEN '2–3.9'
            WHEN imdb_score < 6 THEN '4–5.9' WHEN imdb_score < 8 THEN '6–7.9'
            ELSE '8–10' END AS rating_band,
       COUNT(*) AS title_count
FROM netflix_titles WHERE imdb_score BETWEEN 0 AND 10
GROUP BY rating_band ORDER BY MIN(imdb_score);

-- 09. Missingness profile for key analytical fields.
SELECT 'Genre' AS field_name, COUNT(*) - COUNT(genre) AS missing_count,
       ROUND(100.0 * (COUNT(*) - COUNT(genre)) / COUNT(*), 2) AS missing_pct FROM netflix_titles
UNION ALL SELECT 'Director', COUNT(*) - COUNT(director), ROUND(100.0 * (COUNT(*) - COUNT(director)) / COUNT(*), 2) FROM netflix_titles
UNION ALL SELECT 'IMDb Score', COUNT(*) - COUNT(imdb_score), ROUND(100.0 * (COUNT(*) - COUNT(imdb_score)) / COUNT(*), 2) FROM netflix_titles
UNION ALL SELECT 'Boxoffice', COUNT(*) - COUNT(boxoffice), ROUND(100.0 * (COUNT(*) - COUNT(boxoffice)) / COUNT(*), 2) FROM netflix_titles
UNION ALL SELECT 'Metacritic Score', COUNT(*) - COUNT(metacritic_score), ROUND(100.0 * (COUNT(*) - COUNT(metacritic_score)) / COUNT(*), 2) FROM netflix_titles
ORDER BY missing_pct DESC;

-- 10. Duplicate title strings (not necessarily duplicate records or remakes).
SELECT lower(trim(title)) AS normalized_title, COUNT(*) AS record_count,
       GROUP_CONCAT(content_id) AS content_ids
FROM netflix_titles GROUP BY lower(trim(title)) HAVING COUNT(*) > 1
ORDER BY record_count DESC, normalized_title LIMIT 50;

-- 11. Directors with the most catalog credits.
SELECT trim(director) AS director, COUNT(*) AS title_count
FROM netflix_titles WHERE director IS NOT NULL AND trim(director) <> ''
GROUP BY trim(director) ORDER BY title_count DESC LIMIT 20;

-- 12. Runtime categories by format.
SELECT series_or_movie, runtime, COUNT(*) AS title_count
FROM netflix_titles WHERE runtime IS NOT NULL
GROUP BY series_or_movie, runtime ORDER BY series_or_movie, title_count DESC;

-- 13. Average IMDb score by type and release decade.
SELECT series_or_movie,
       (CAST(strftime('%Y', date(release_date)) AS INTEGER) / 10) * 10 AS release_decade,
       COUNT(imdb_score) AS rated_titles, ROUND(AVG(imdb_score), 2) AS avg_imdb
FROM netflix_titles WHERE date(release_date) IS NOT NULL
GROUP BY series_or_movie, release_decade ORDER BY release_decade, series_or_movie;

-- 14. Production houses with the most catalog records.
SELECT trim(production_house) AS production_house, COUNT(*) AS title_count
FROM netflix_titles WHERE production_house IS NOT NULL AND trim(production_house) <> ''
GROUP BY trim(production_house) ORDER BY title_count DESC LIMIT 20;

-- 15. Awards coverage and average IMDb rating.
SELECT CASE WHEN awards_received IS NULL THEN 'Not reported'
            WHEN awards_received = 0 THEN 'Zero awards recorded' ELSE 'One or more recorded' END AS awards_group,
       COUNT(*) AS title_count, ROUND(AVG(imdb_score), 2) AS avg_imdb
FROM netflix_titles GROUP BY awards_group ORDER BY title_count DESC;

-- 16. Potential invalid score values (must be 0–10 for IMDb, 0–100 for RT/Metacritic).
SELECT content_id, title, imdb_score, rotten_tomatoes_score, metacritic_score
FROM netflix_titles
WHERE (imdb_score IS NOT NULL AND (imdb_score < 0 OR imdb_score > 10))
   OR (rotten_tomatoes_score IS NOT NULL AND (rotten_tomatoes_score < 0 OR rotten_tomatoes_score > 100))
   OR (metacritic_score IS NOT NULL AND (metacritic_score < 0 OR metacritic_score > 100));

-- 17. Netflix addition-date coverage by month (snapshot metadata, not viewing activity).
SELECT strftime('%Y-%m', date(netflix_release_date)) AS added_month,
       COUNT(*) AS titles_added
FROM netflix_titles WHERE date(netflix_release_date) IS NOT NULL
GROUP BY added_month ORDER BY added_month;

-- 18. Genre by format (genre-tag appearances, each title may contribute multiple rows).
WITH RECURSIVE split(content_id, series_or_movie, rest, genre) AS (
  SELECT content_id, series_or_movie, COALESCE(genre, '') || ',', '' FROM netflix_titles
  UNION ALL
  SELECT content_id, series_or_movie, substr(rest, instr(rest, ',') + 1), trim(substr(rest, 1, instr(rest, ',') - 1))
  FROM split WHERE rest <> ''
)
SELECT genre, series_or_movie, COUNT(DISTINCT content_id) AS title_count
FROM split WHERE genre <> '' GROUP BY genre, series_or_movie
ORDER BY genre, title_count DESC;

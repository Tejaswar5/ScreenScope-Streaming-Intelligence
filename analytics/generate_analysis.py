"""Generate factual data-quality, data-dictionary and business-insight artifacts."""
from __future__ import annotations
from collections import Counter
from pathlib import Path
import json
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data" / "Netflix dataset.csv"
OUT = ROOT / "analytics" / "output"
DESCRIPTIONS = {
    "Title": "Catalog title name.", "Genre": "Comma-separated genre labels; a title can contribute to multiple genre counts.",
    "Tags": "Comma-separated discovery/category tags supplied with the source catalog.",
    "Languages": "Language metadata associated with the title; source conventions may list multiple values.",
    "Series or Movie": "Content format label (Movie or Series in this snapshot).", "Hidden Gem Score": "Source-provided hidden-gem score; source scale is not independently documented here.",
    "Country": "Country metadata; multiple countries may be comma-separated.", "Runtime": "Source-provided runtime bucket/string, not a normalized duration in minutes.",
    "Director": "Director metadata.", "Writer": "Writer metadata.", "Actors": "Cast/actor metadata; may contain comma-separated names.",
    "View Rating": "Content/viewing age rating label (for example, R).", "IMDb Score": "IMDb rating score as supplied in the CSV (0–10 scale).",
    "Rotten Tomatoes Score": "Rotten Tomatoes score as supplied by the source (typically 0–100).", "Metacritic Score": "Metacritic score as supplied by the source (typically 0–100).",
    "Awards Received": "Number of awards recorded in the source, where reported.", "Awards Nominated For": "Number of award nominations recorded in the source, where reported.",
    "Boxoffice": "Box-office text value; currency/format normalization is not applied in this snapshot.", "Release Date": "Original release date as a source-formatted string.",
    "Netflix Release Date": "Netflix catalog-addition date as a source-formatted string.", "Production House": "Production company/house metadata.",
    "Netflix Link": "Source Netflix title URL; availability may change and is not checked live.", "IMDb Link": "Source IMDb URL.",
    "Summary": "Text synopsis used in discovery and recommendation features.", "IMDb Votes": "IMDb vote count as supplied by the source.",
    "Image": "Source image URL.", "Poster": "Source poster URL.", "TMDb Trailer": "Source trailer URL.", "Trailer Site": "Trailer hosting/site label.",
}

def read_source() -> pd.DataFrame:
    for encoding in ("utf-8-sig", "utf-8", "ISO-8859-1"):
        try:
            return pd.read_csv(SOURCE, encoding=encoding, low_memory=False)
        except UnicodeDecodeError:
            continue
    raise RuntimeError("Unable to decode the source CSV using supported encodings.")

def split_tags(series: pd.Series) -> Counter:
    counts: Counter = Counter()
    for value in series.dropna():
        counts.update(part.strip() for part in str(value).replace(";", ",").split(",") if part.strip())
    return counts

def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    df = read_source()
    row_count, col_count = df.shape
    exact_duplicates = int(df.duplicated().sum())
    duplicate_title_rows = int(df["Title"].astype("string").str.strip().str.casefold().duplicated(keep=False).sum())
    unique_titles = int(df["Title"].nunique(dropna=True))
    dictionary = pd.DataFrame([
        {
            "column": str(column), "pandas_dtype": str(df[column].dtype),
            "description": DESCRIPTIONS.get(str(column), "Source-provided catalog metadata; inspect original source conventions."),
            "non_null_count": int(df[column].notna().sum()), "missing_count": int(df[column].isna().sum()),
            "missing_pct": round(float(df[column].isna().mean() * 100), 2),
            "distinct_non_null_values": int(df[column].nunique(dropna=True)),
            "example_value": str(df[column].dropna().iloc[0])[:140] if df[column].notna().any() else "",
        } for column in df.columns
    ])
    dictionary.to_csv(OUT / "DATA_DICTIONARY.csv", index=False, encoding="utf-8-sig")

    missing = df.isna().sum().sort_values(ascending=False)
    release_dates = pd.to_datetime(df.get("Release Date"), errors="coerce", dayfirst=True, format="mixed")
    # Mirror backend rule: two-digit year parsing that lands in the future maps back one century.
    release_years = release_dates.dt.year.where(release_dates.dt.year <= pd.Timestamp.now().year, release_dates.dt.year - 100)
    added_dates = pd.to_datetime(df.get("Netflix Release Date"), errors="coerce", dayfirst=False, format="mixed")
    invalid_release = int((df["Release Date"].notna() & release_dates.isna()).sum())
    invalid_added = int((df["Netflix Release Date"].notna() & added_dates.isna()).sum())
    type_counts = df["Series or Movie"].value_counts(dropna=False)
    rating_by_type = df.groupby("Series or Movie", dropna=False)["IMDb Score"].agg(["count", "mean", "median"]).round(2)
    genres = split_tags(df["Genre"])
    countries = split_tags(df["Country"])
    netflix_additions = added_dates.dt.year.value_counts().sort_index()
    release_distribution = release_years.dropna().astype(int).value_counts().sort_index()

    lines = [
        "# Netflix catalog data-quality report", "",
        f"**Source:** `{SOURCE.relative_to(ROOT).as_posix()}`  ",
        f"**Rows:** {row_count:,} · **Columns:** {col_count:,} · **Generated:** {pd.Timestamp.now().date()}", "",
        "## Record integrity", "",
        f"- Exact duplicate rows: **{exact_duplicates:,}**.",
        f"- Distinct non-null title strings: **{unique_titles:,}**.",
        f"- Rows whose normalized title appears more than once: **{duplicate_title_rows:,}**. These may represent alternate editions or repeated title names; they are not automatically deleted.",
        f"- Missing title cells: **{int(df['Title'].isna().sum()):,}**.", "",
        "## Missing values by field", "",
        "| Field | Missing | Missing % |", "|---|---:|---:|",
    ]
    for col, count in missing.items():
        if count:
            lines.append(f"| {col} | {int(count):,} | {count / row_count * 100:.2f}% |")
    lines += ["", "## Validation checks", "",
              f"- Nonblank original release-date values that could not be parsed: **{invalid_release:,}**.",
              f"- Nonblank Netflix-added-date values that could not be parsed: **{invalid_added:,}**.",
              f"- Parsed original release years: **{int(release_years.notna().sum()):,}** ({int(release_years.dropna().min()) if release_years.notna().any() else 'n/a'} to {int(release_years.dropna().max()) if release_years.notna().any() else 'n/a'} after two-digit-year normalization).",
              f"- Parsed Netflix added dates: **{int(added_dates.notna().sum()):,}** ({added_dates.min().date() if added_dates.notna().any() else 'n/a'} to {added_dates.max().date() if added_dates.notna().any() else 'n/a'}).",
              "- IMDb score values outside the expected 0–10 range: **" + str(int(((df['IMDb Score'].notna()) & ((df['IMDb Score'] < 0) | (df['IMDb Score'] > 10))).sum())) + "**.",
              "- Rotten Tomatoes / Metacritic values outside the expected 0–100 range: **" + str(int(sum(((df[c].notna()) & ((df[c] < 0) | (df[c] > 100))).sum() for c in ['Rotten Tomatoes Score', 'Metacritic Score']))) + "**.", "",
              "## Content format", "", "| Format | Records |", "|---|---:|"]
    for name, value in type_counts.items(): lines.append(f"| {name} | {int(value):,} |")
    lines += ["", "## Interpretation notes", "",
              "- Missing values are not automatically evidence of a bad record: some providers do not publish every field for every title.",
              "- Genre and country are multi-value strings. Their split counts are tag appearances and can exceed the number of titles.",
              "- Source date strings are mixed-format. Review the row-level source before changing ambiguous dates.",
              "- This static dataset does not contain Netflix views, watch time, impressions, retention or revenue. It cannot support those KPIs or their forecasts.",
    ]
    (OUT / "DATA_QUALITY_REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    movie_count = int((df["Series or Movie"] == "Movie").sum())
    series_count = int((df["Series or Movie"] == "Series").sum())
    rated = df.dropna(subset=["IMDb Score"])
    overall_rating = float(rated["IMDb Score"].mean())
    rating_type = df.groupby("Series or Movie")["IMDb Score"].mean()
    genre_top = genres.most_common(5)
    top_add_year = netflix_additions.idxmax() if len(netflix_additions) else None
    top_add_count = int(netflix_additions.max()) if len(netflix_additions) else 0
    insights = [
        "# Dataset-derived business insights", "",
        f"**Snapshot size:** {row_count:,} rows, with {movie_count:,} movies ({movie_count / row_count * 100:.1f}%) and {series_count:,} series ({series_count / row_count * 100:.1f}%).",
        "",
        "## Observations", "",
        f"1. **Movies are the larger format:** movies account for {movie_count / row_count * 100:.1f}% of records; series account for {series_count / row_count * 100:.1f}%.",
        f"2. **Average IMDb score:** the overall mean among {len(rated):,} records with a score is {overall_rating:.2f}/10.",
        f"3. **Format rating difference:** average IMDb score is {rating_type.get('Movie', float('nan')):.2f} for movies and {rating_type.get('Series', float('nan')):.2f} for series. This is descriptive association, not evidence that format causes ratings.",
        "4. **Most frequent genre tags:** " + "; ".join(f"{name} ({count:,} tag appearances)" for name, count in genre_top) + ". One title can contribute multiple genre tags.",
        f"5. **Netflix-added-date coverage:** {int(added_dates.notna().sum()):,} rows have parseable addition dates. The largest calendar-year group is {top_add_year} with {top_add_count:,} titles in this source snapshot." if top_add_year is not None else "5. Netflix-added-date values could not be summarized.",
        "",
        "## Decisions and caveats", "",
        "- Prioritize filling fields with the greatest missingness only when a reliable source exists; Boxoffice, Metacritic Score and Production House have substantial gaps.",
        "- Do not rank catalog quality solely by IMDb score: score coverage and IMDb vote counts vary by title.",
        "- Do not treat genre/country tag appearances as mutually exclusive title counts.",
        "- These are descriptive insights from a supplied catalog snapshot. They are not live Netflix KPIs and do not measure viewing, engagement, retention, recommendation conversion or revenue.",
    ]
    (OUT / "BUSINESS_INSIGHTS.md").write_text("\n".join(insights) + "\n", encoding="utf-8")
    summary = {"rows": row_count, "columns": col_count, "exact_duplicates": exact_duplicates, "unique_titles": unique_titles,
               "movies": movie_count, "series": series_count, "avg_imdb": round(overall_rating, 2),
               "top_genres": genre_top, "generated": str(pd.Timestamp.now())}
    (OUT / "analysis_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"Generated analysis outputs from {row_count:,} rows / {col_count} columns in {OUT}")

if __name__ == "__main__":
    main()

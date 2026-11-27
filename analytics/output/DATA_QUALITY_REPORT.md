# Netflix catalog data-quality report

**Source:** `data/Netflix dataset.csv`  
**Rows:** 9,425 · **Columns:** 29 · **Generated:** 2026-11-27

## Record integrity

- Exact duplicate rows: **0**.
- Distinct non-null title strings: **9,166**.
- Rows whose normalized title appears more than once: **520**. These may represent alternate editions or repeated title names; they are not automatically deleted.
- Missing title cells: **0**.

## Missing values by field

| Field | Missing | Missing % |
|---|---:|---:|
| Boxoffice | 5,671 | 60.17% |
| Metacritic Score | 5,343 | 56.69% |
| Production House | 5,032 | 53.39% |
| Awards Received | 4,199 | 44.55% |
| Rotten Tomatoes Score | 3,980 | 42.23% |
| Awards Nominated For | 3,049 | 32.35% |
| View Rating | 2,598 | 27.56% |
| Director | 2,305 | 24.46% |
| Writer | 1,810 | 19.20% |
| Poster | 938 | 9.95% |
| IMDb Link | 324 | 3.44% |
| Release Date | 208 | 2.21% |
| Languages | 170 | 1.80% |
| Actors | 111 | 1.18% |
| Tags | 36 | 0.38% |
| Genre | 25 | 0.27% |
| Country | 11 | 0.12% |
| Hidden Gem Score | 10 | 0.11% |
| IMDb Votes | 10 | 0.11% |
| IMDb Score | 8 | 0.08% |
| Summary | 5 | 0.05% |
| Runtime | 1 | 0.01% |
| Trailer Site | 1 | 0.01% |

## Validation checks

- Nonblank original release-date values that could not be parsed: **0**.
- Nonblank Netflix-added-date values that could not be parsed: **0**.
- Parsed original release years: **9,217** (1927 to 2025 after two-digit-year normalization).
- Parsed Netflix added dates: **9,425** (2015-04-14 to 2021-03-04).
- IMDb score values outside the expected 0–10 range: **0**.
- Rotten Tomatoes / Metacritic values outside the expected 0–100 range: **0**.

## Content format

| Format | Records |
|---|---:|
| Movie | 7,010 |
| Series | 2,415 |

## Interpretation notes

- Missing values are not automatically evidence of a bad record: some providers do not publish every field for every title.
- Genre and country are multi-value strings. Their split counts are tag appearances and can exceed the number of titles.
- Source date strings are mixed-format. Review the row-level source before changing ambiguous dates.
- This static dataset does not contain Netflix views, watch time, impressions, retention or revenue. It cannot support those KPIs or their forecasts.

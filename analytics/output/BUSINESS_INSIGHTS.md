# Dataset-derived business insights

**Snapshot size:** 9,425 rows, with 7,010 movies (74.4%) and 2,415 series (25.6%).

## Observations

1. **Movies are the larger format:** movies account for 74.4% of records; series account for 25.6%.
2. **Average IMDb score:** the overall mean among 9,417 records with a score is 6.96/10.
3. **Format rating difference:** average IMDb score is 6.75 for movies and 7.54 for series. This is descriptive association, not evidence that format causes ratings.
4. **Most frequent genre tags:** Drama (4,803 tag appearances); Comedy (3,305 tag appearances); Action (2,149 tag appearances); Thriller (2,071 tag appearances); Romance (1,812 tag appearances). One title can contribute multiple genre tags.
5. **Netflix-added-date coverage:** 9,425 rows have parseable addition dates. The largest calendar-year group is 2015 with 2,775 titles in this source snapshot.

## Decisions and caveats

- Prioritize filling fields with the greatest missingness only when a reliable source exists; Boxoffice, Metacritic Score and Production House have substantial gaps.
- Do not rank catalog quality solely by IMDb score: score coverage and IMDb vote counts vary by title.
- Do not treat genre/country tag appearances as mutually exclusive title counts.
- These are descriptive insights from a supplied catalog snapshot. They are not live Netflix KPIs and do not measure viewing, engagement, retention, recommendation conversion or revenue.

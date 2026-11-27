# Portfolio demo script (about 90 seconds)

Use the local app or a deployed environment only after completing `QA_CHECKLIST.md`. Record your own screen after testing; this repository does not include fabricated screenshots or a pretend deployment URL.

1. **Dashboard (10 sec):** show catalog size, movie/series split, average IMDb score and the genre chart. State that the metrics describe the supplied static snapshot.
2. **Discover (20 sec):** search a multi-word query, switch on relevance search, use release year and IMDb filters, then compare two or three titles. Explain the TF-IDF metadata score accurately; do not call it an embedding similarity score.
3. **Recommendations (10 sec):** choose genres and format, generate results, and point out the shared genre/cast/director reasons attached to a match.
4. **Analytics (20 sec):** explain the top genre tags, rating differences by format and largest metadata gaps. Show the forecast panel. If the validation gate withholds a projection, explain that the model did not beat the baseline and the app avoids making up a future number.
5. **AI Analyst (15 sec):** ask a grounded question such as “How many movies are in the catalog?” Show the dataset source metadata. State whether the active response mode is local catalog or a configured live provider.
6. **Dataset Studio (10 sec):** show the preview and explain that dataset replacement is administrator-only and validates a candidate before activation. Do not upload your production catalog during a public demo.

Before publishing a recording, hide email addresses, tokens, `.env` contents, private provider dashboards and non-public data. Add screenshots to your GitHub README only after capturing them from the final tested app.

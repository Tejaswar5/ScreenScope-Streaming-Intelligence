# ScreenScope manual QA checklist

Automated checks do not replace a browser walkthrough. Complete this checklist against the exact environment you plan to demonstrate.

## Local startup
- [ ] Backend starts and `/api/v1/health` reports `dataset_loaded: true`.
- [ ] Frontend Vite server starts and loads without console errors.
- [ ] Browser network panel shows API calls reaching `/api/v1` (not a CORS failure).
- [ ] Refreshing a nested route (for example `/analytics`) works.

## Public catalog workflows
- [ ] Dashboard cards and KPIs agree with `/api/v1/stats`.
- [ ] Discover search returns matching results and shows a useful no-results state.
- [ ] Relevance search returns ranked records and explains that scores are TF-IDF metadata relevance.
- [ ] Format, genre, country, release year, Netflix-added year, runtime and IMDb score filters combine correctly.
- [ ] Sorting and pagination retain the selected filters.
- [ ] Filtered CSV export contains the same filter selection.
- [ ] Title details show available metadata and a safe poster fallback.
- [ ] Similar-title recommendations display matching metadata reasons.
- [ ] Side-by-side comparison works with one, two and three records; a fourth selection is prevented.
- [ ] Analytics KPIs and charts reflect the current dataset.
- [ ] PDF export opens and contains the expected report content.
- [ ] Release-trend section either shows a validated estimate or clearly explains why it withheld one.

## Account and private data workflows
- [ ] Register a new account and sign in.
- [ ] Sign out and confirm private pages request authentication.
- [ ] Add a title to My List, refresh, and confirm it persists.
- [ ] Remove a title from My List and confirm it disappears.
- [ ] Create an AI conversation, send a prompt, reload it and rename/delete it.
- [ ] Confirm a second user cannot open the first user's conversations or watchlist.

## Admin dataset workflow
- [ ] A normal account cannot import files and receives HTTP 403 from the protected API.
- [ ] An account listed in `ADMIN_EMAILS` sees the dataset import interface.
- [ ] Invalid CSV/XLSX is rejected and the active catalog is unchanged.
- [ ] Valid CSV/XLSX preview is validated before the active catalog changes.
- [ ] Import history is visible only to configured administrators.

## Responsive and accessibility checks
- [ ] Test at 1440px desktop, 1024px tablet and 375px mobile widths.
- [ ] Mobile navigation opens, closes and navigates correctly.
- [ ] Keyboard users can reach form controls and action buttons.
- [ ] Form errors, loading states and empty states are readable.
- [ ] Images have alt text or a visible fallback.

## Evidence for portfolio
- [ ] Capture screenshots of Dashboard, Discover with filters, Analytics, AI Analyst, Dataset Studio and My List.
- [ ] Record a 60–120 second walkthrough using only data and accounts you are allowed to share.
- [ ] Do not publish API keys, `.env`, database files, real personal information or private test accounts.
- [ ] Add deployment URL only after the deployed app and database have been checked end-to-end.

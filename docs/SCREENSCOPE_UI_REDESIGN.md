# ScreenScope UI redesign notes

## Visual direction

The frontend has been refreshed around a streaming-service discovery layout inspired by the supplied reference: one sticky horizontal header, a restrained five-link primary navigation, a cinematic featured title area, and horizontally scrolling content rails. The interface uses charcoal/black surfaces, white text, muted gray metadata and red only for key actions and active states. Inter is the primary UI font with Roboto/Arial fallbacks.

## Primary navigation

Only the following links appear in the primary navigation: Home, Discover, My List, Analytics and AI Analyst. Search is an action button. Less-frequent tools (Recommendations, Dataset Studio and Settings) remain available from contextual links/account menu so they are not promoted into the main navigation.

## Catalog actions

The source dataset already contains `Netflix Link` and `TMDb Trailer` fields. Cards and title details expose Watch Now / Trailer actions only when a valid HTTPS URL exists in those fields. The UI notes that provider availability may vary; a catalog URL is not treated as proof of current regional availability. No fallback or fabricated streaming/trailer URL is created.

## Preserved functionality

Existing FastAPI endpoints and React routes remain in place for discovery, filters, TF-IDF relevance search, title recommendations, personalized recommendations, My List, analytics, PDF/CSV exports, dataset management, authentication, settings and AI Analyst conversations. The API's dataset name remains a source-data reference, not application branding.

## Verification performed during this refresh

- Python backend test files passed individually: `test_domain_regressions.py` (4), `test_analytics_extensions.py` (2), and `test_api.py` (7), for 13 tests total.
- 21 frontend JavaScript/JSX files passed TypeScript parser syntax checks; all relative imports resolved.
- Vite/Vitest execution and browser-based responsive testing were not completed in this build environment because npm registry installation timed out and the dependencies were not cached. Run `npm install`, `npm test` and `npm run build` locally from `frontend/` before treating the frontend build as verified.

# ZIP repair and verification notes

The supplied archive had 138 entries, no directory paths, and duplicate basenames.
The folder layout in this repaired copy was reconstructed from the file sequence, Python
imports, frontend relative imports, and the original README's documented project tree.

- The active application is the FastAPI backend plus React/Vite frontend.
- The original Flask application is kept under `legacy_flask/` for regression/reference use.
- Empty Python package marker files were given descriptive docstrings; they were not missing
  application logic.
- The copied `domain_services/persistence.py` was omitted from the FastAPI app because it is the obsolete Flask-session persistence layer; the maintained copy remains under `legacy_flask/services/`.
- The generated `nci_modernized.sqlite3` runtime database was omitted because the app creates
  its local database schema on startup and the file is ignored by Git.
- The unrelated `teja.py` example and old standalone genre prototype were isolated under
  `legacy_flask/archive/`; they are not part of the modern runtime. The prototype's hard-coded
  local Windows path was replaced with a relative dataset path.

Because the input ZIP did not include folder names, path reconstruction is an informed repair.
The test and build results in `docs/VERIFICATION_REPORT.md` describe what was actually run here.

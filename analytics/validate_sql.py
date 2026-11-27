"""Load and syntax-check every SQL cookbook statement using Python SQLite."""
from pathlib import Path
import sqlite3
ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "analytics" / "output" / "streamiq_analytics.sqlite3"
SQL = ROOT / "analytics" / "sql" / "queries.sql"
if not DB.exists():
    raise SystemExit("Analytics SQLite database not found. Run python analytics/load_sqlite.py first.")
with sqlite3.connect(DB) as connection:
    connection.executescript(SQL.read_text(encoding="utf-8"))
    count = connection.execute("SELECT COUNT(*) FROM netflix_titles").fetchone()[0]
print(f"SQL cookbook syntax passed; {count:,} catalog records available.")

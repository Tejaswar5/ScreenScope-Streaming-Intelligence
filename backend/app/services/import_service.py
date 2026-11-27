from pathlib import Path
import pandas as pd
from app.domain_services.data_service import DatasetService

REQUIRED_COLUMNS = ("Title", "Series or Movie")

def load_and_validate(path: str | Path, suffix: str) -> tuple[DatasetService, dict]:
    frame = pd.read_csv(path, low_memory=False) if suffix.lower() == ".csv" else pd.read_excel(path)
    missing = [column for column in REQUIRED_COLUMNS if column not in frame.columns]
    if missing:
        raise ValueError("Missing required columns: " + ", ".join(missing))
    blank_titles = int(frame["Title"].isna().sum())
    duplicates = int(frame.duplicated().sum())
    service = DatasetService(frame, str(path))
    report = {"blank_titles": blank_titles, "duplicate_rows": duplicates, "duplicates_removed": service.exact_duplicates_removed,
              "columns": service.columns, "missing_values": {str(k): int(v) for k,v in frame.isna().sum().items()}}
    return service, report

from sqlalchemy import select, desc
from sqlalchemy.orm import Session
from app.models import ImportJob

class ImportRepository:
    def __init__(self, db: Session): self.db = db
    def create(self, filename: str, status: str, rows_seen: int, rows_loaded: int, report: dict):
        job = ImportJob(filename=filename, status=status, rows_seen=rows_seen, rows_loaded=rows_loaded, report=report)
        self.db.add(job); self.db.commit(); self.db.refresh(job); return job
    def recent(self, limit: int = 50): return self.db.scalars(select(ImportJob).order_by(desc(ImportJob.created_at)).limit(limit)).all()

from sqlalchemy.orm import Session
from app.models import AppSetting

class SettingsRepository:
    def __init__(self, db: Session): self.db = db
    def get(self, key: str):
        row = self.db.get(AppSetting, key)
        return row.value if row else None
    def set(self, key: str, value: str):
        row = self.db.get(AppSetting, key)
        if row: row.value = value
        else: self.db.add(AppSetting(key=key, value=value))
        self.db.commit()

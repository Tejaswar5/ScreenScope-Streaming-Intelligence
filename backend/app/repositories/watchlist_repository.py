from sqlalchemy import select, desc
from sqlalchemy.orm import Session
from app.models import WatchlistItem

class WatchlistRepository:
    def __init__(self, db: Session): self.db = db
    def list_for_user(self, user_id: int): return self.db.scalars(select(WatchlistItem).where(WatchlistItem.user_id == user_id).order_by(desc(WatchlistItem.created_at))).all()
    def contains(self, user_id: int, content_id: int): return self.db.scalar(select(WatchlistItem).where(WatchlistItem.user_id == user_id, WatchlistItem.content_id == content_id)) is not None
    def add(self, user_id: int, content_id: int):
        if not self.contains(user_id, content_id):
            self.db.add(WatchlistItem(user_id=user_id, content_id=content_id)); self.db.commit()
    def remove(self, user_id: int, content_id: int):
        row = self.db.scalar(select(WatchlistItem).where(WatchlistItem.user_id == user_id, WatchlistItem.content_id == content_id))
        if not row: return False
        self.db.delete(row); self.db.commit(); return True

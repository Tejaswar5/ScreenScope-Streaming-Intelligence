import secrets
from datetime import datetime, timezone
from sqlalchemy import select, desc
from sqlalchemy.orm import Session, selectinload
from app.models import Conversation, ChatMessage

class ConversationRepository:
    def __init__(self, db: Session): self.db = db
    def list_for_user(self, user_id: int):
        return self.db.scalars(select(Conversation).where(Conversation.user_id == user_id).order_by(desc(Conversation.updated_at))).all()
    def get(self, user_id: int, public_id: str):
        return self.db.scalar(select(Conversation).options(selectinload(Conversation.messages)).where(Conversation.user_id == user_id, Conversation.public_id == public_id))
    def create(self, user_id: int, title: str):
        row = Conversation(public_id=secrets.token_urlsafe(18), user_id=user_id, title=title.strip()[:120])
        self.db.add(row); self.db.commit(); self.db.refresh(row)
        return row
    def create_pending(self, user_id: int, title: str):
        row = Conversation(public_id=secrets.token_urlsafe(18), user_id=user_id, title=title[:60])
        self.db.add(row); self.db.flush()
        return row
    def rename(self, user_id: int, public_id: str, title: str):
        row = self.db.scalar(select(Conversation).where(Conversation.user_id == user_id, Conversation.public_id == public_id))
        if not row: return None
        row.title = title.strip(); self.db.commit(); return row
    def delete(self, user_id: int, public_id: str):
        row = self.db.scalar(select(Conversation).where(Conversation.user_id == user_id, Conversation.public_id == public_id))
        if not row: return False
        self.db.delete(row); self.db.commit(); return True
    def add_message(self, conversation_id: int, role: str, content: str, metadata: dict | None = None, commit: bool = True):
        row = ChatMessage(conversation_id=conversation_id, role=role, content=content, metadata_json=metadata or {})
        self.db.add(row)
        if commit: self.db.commit()
        return row
    def touch(self, conversation: Conversation):
        conversation.updated_at = datetime.now(timezone.utc)
        self.db.commit()

from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import User

class UserRepository:
    def __init__(self, db: Session): self.db = db
    def get_by_email(self, email: str): return self.db.scalar(select(User).where(User.email == email.lower().strip()))
    def get_by_id(self, user_id: int): return self.db.get(User, user_id)
    def create(self, email: str, password_hash: str, display_name: str):
        user = User(email=email.lower().strip(), password_hash=password_hash, display_name=display_name.strip())
        self.db.add(user); self.db.commit(); self.db.refresh(user)
        return user

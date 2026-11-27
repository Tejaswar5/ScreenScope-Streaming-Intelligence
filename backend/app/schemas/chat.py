from pydantic import BaseModel, Field

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    conversation_id: str | None = Field(default=None, max_length=64)

class ConversationCreate(BaseModel):
    title: str = Field(default="New conversation", min_length=1, max_length=120)

class ConversationRename(BaseModel):
    title: str = Field(min_length=1, max_length=120)

from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.schemas.common import ChatText


class ChatIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: ChatText
    conversation_id: UUID | None = None

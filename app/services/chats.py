from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.constants import FULL_TURNS, MAX_TURNS, RECENT_TURNS, MessageType
from app.core.errors import NotFound
from app.models.chat import Conversation, Message
from app.models.users import User


def open_conversation(
    session: Session, user: User, conversation_id: UUID | None, is_guest: bool
) -> UUID:
    if conversation_id is None:
        conversation = Conversation(user_id=user.id, is_guest=is_guest)
        session.add(conversation)
        session.commit()
        return conversation.id

    conversation = session.get(Conversation, conversation_id)
    if conversation is None or conversation.user_id != user.id or conversation.is_guest != is_guest:
        raise NotFound("Conversation not found")
    return conversation.id


def load_messages(session: Session, conversation_id: UUID) -> list[dict]:
    query = (
        select(Message.content)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.id)
    )
    return list(session.scalars(query))


def save_messages(session: Session, conversation_id: UUID, messages: list[dict]) -> None:
    for content in messages:
        session.add(Message(conversation_id=conversation_id, content=content))
    session.commit()


def trim_history(messages: list[dict]) -> list[dict]:
    """Keep the last turns in full, then only what was said, then only the user's words."""
    turns_ago = sum(message["type"] == MessageType.USER_INPUT for message in messages)

    kept = []
    for message in messages:
        if message["type"] == MessageType.USER_INPUT:
            turns_ago -= 1
            keep = turns_ago < MAX_TURNS
        elif message["type"] == MessageType.MODEL_OUTPUT:
            keep = turns_ago < RECENT_TURNS
        else:
            keep = turns_ago < FULL_TURNS
        if keep:
            kept.append(message)
    return kept

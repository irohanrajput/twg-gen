from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from app.dependencies import CurrentUser, SessionDep, TokenDep
from app.schemas.chat import ChatIn
from app.services import chats, genie

router = APIRouter(prefix="/api/chat", tags=["genie"])


@router.post("")
def chat(
    data: ChatIn, user: CurrentUser, token: TokenDep, session: SessionDep
) -> StreamingResponse:
    conversation_id = chats.open_conversation(session, user, data.conversation_id)
    events = genie.chat(session, user, token, conversation_id, data.message)
    return StreamingResponse(events, media_type="text/event-stream")

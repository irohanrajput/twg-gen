from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from app.dependencies import CartUser, SessionDep, TokenDep
from app.schemas.chat import ChatIn
from app.services import chats, genie
from app.services.tokens import read_token

router = APIRouter(prefix="/api/chat", tags=["genie"])


@router.post("")
def chat(data: ChatIn, user: CartUser, token: TokenDep, session: SessionDep) -> StreamingResponse:
    is_guest = read_token(token).is_guest
    conversation_id = chats.open_conversation(session, user, data.conversation_id, is_guest)
    events = genie.chat(session, user, token, conversation_id, data.message, is_guest)
    return StreamingResponse(events, media_type="text/event-stream")

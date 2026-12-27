from fastapi import APIRouter

from app.dependencies import CurrentUser
from app.schemas.speech import RecordingIn, SpeechOut
from app.services import speech

router = APIRouter(prefix="/api/speech", tags=["genie"])


@router.post("")
async def transcribe(data: RecordingIn, user: CurrentUser) -> SpeechOut:
    return await speech.transcribe(user, data)

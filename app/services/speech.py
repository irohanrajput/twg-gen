from google.genai import types

from app.core.config import settings
from app.core.logs import log_event
from app.core.prompts import TRANSCRIBE_PROMPT
from app.models.users import User
from app.schemas.speech import RecordingIn, SpeechOut, Transcript
from app.services.model import client


async def transcribe(user: User, recording: RecordingIn) -> SpeechOut:
    response = await client.aio.models.generate_content(
        model=settings.gemini_model,
        contents=[types.Part.from_bytes(data=recording.audio, mime_type=recording.type)],
        config=types.GenerateContentConfig(
            system_instruction=TRANSCRIBE_PROMPT,
            temperature=0,
            response_mime_type="application/json",
            response_schema=Transcript,
        ),
    )
    transcript = Transcript.model_validate_json(response.text)
    log_event("speech_transcribed", user_id=user.id, has_speech=transcript.has_speech)
    return SpeechOut(text=transcript.text if transcript.has_speech else "")

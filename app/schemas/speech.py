from typing import Annotated

from pydantic import Base64Bytes, BaseModel, ConfigDict, Field

from app.core.constants import MAX_AUDIO_LENGTH, AudioType


class RecordingIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    audio: Annotated[Base64Bytes, Field(min_length=1, max_length=MAX_AUDIO_LENGTH)]
    type: AudioType


class Transcript(BaseModel):
    has_speech: bool
    text: str


class SpeechOut(BaseModel):
    text: str

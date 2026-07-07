from typing import Literal

from pydantic import BaseModel, Field


class TranscriptSegment(BaseModel):
    text: str
    start: float  # seconds from audio start
    end: float  # seconds from audio start
    confidence: float = Field(ge=0.0, le=1.0)


class Transcript(BaseModel):
    """What any STT provider returns for a chunk of audio."""

    text: str
    language: str | None = None
    confidence: float = Field(ge=0.0, le=1.0)
    duration: float = 0.0  # seconds of audio transcribed
    model: str | None = None  # provider/model that produced it, for eval + telemetry
    segments: list[TranscriptSegment] = Field(default_factory=list)


# --- WebSocket outbound messages (consumed by the frontend in step 4) ---


class PartialTranscript(BaseModel):
    type: Literal["partial"] = "partial"
    text: str
    confidence: float


class FinalTranscript(BaseModel):
    type: Literal["final"] = "final"
    text: str
    confidence: float
    language: str | None = None
    duration: float = 0.0
    model: str | None = None

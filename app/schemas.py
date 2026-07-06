from pydantic import BaseModel, Field


class Segment(BaseModel):
    speaker: str = Field(..., examples=["SPEAKER_00"])
    start: float = Field(..., ge=0, examples=[0.2])
    end: float = Field(..., ge=0, examples=[3.7])
    text: str = Field(..., examples=["Bonjour, comment allez-vous ?"])


class TranscriptionResponse(BaseModel):
    filename: str
    detected_speakers: int
    transcript: str
    segments: list[Segment]


class HealthResponse(BaseModel):
    status: str
    device: str
    whisper_model: str
    diarization_model: str

import logging
import tempfile
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.schemas import HealthResponse, TranscriptionResponse
from app.services.audio import (
    convert_to_wav,
    extract_audio_segment,
    save_upload_file,
    validate_audio_extension,
)
from app.services.diarization import diarize_audio, get_device
from app.services.segments import (
    assign_speakers,
    build_transcript,
    filter_short_segments,
    merge_close_segments,
)
from app.services.speech_to_text import transcribe_audio, transcribe_audio_text


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

APP_DIR = Path(__file__).resolve().parent
STATIC_DIR = APP_DIR / "static"


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Affiche un avertissement clair si pyannote ne pourra pas être chargé."""
    if not settings.hf_token:
        logger.warning(
            "HF_TOKEN est absent. /health fonctionne, mais /transcribe aura besoin d'un token "
            "Hugging Face valide pour charger pyannote."
        )
    yield


app = FastAPI(
    title="Conversation Transcriber",
    description="Transcription de conversations françaises avec séparation des locuteurs.",
    version="1.0.0",
    lifespan=lifespan,
)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    """Sert l'interface web statique."""
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    """Retourne l'état minimal de l'API sans charger les modèles lourds."""
    return HealthResponse(
        status="ok",
        device=get_device(),
        whisper_model=settings.whisper_model,
        diarization_model=settings.diarization_model,
    )


@app.post("/transcribe", response_model=TranscriptionResponse)
async def transcribe(
    file: UploadFile = File(...),
    num_speakers: int | None = Form(default=None),
) -> TranscriptionResponse:
    """Pipeline complet : upload, conversion, diarisation, transcription et nettoyage."""
    filename = file.filename or "audio"
    validate_audio_extension(filename)

    selected_speakers = num_speakers if num_speakers and num_speakers > 0 else None

    with tempfile.TemporaryDirectory(prefix="conversation-transcriber-") as temp_dir:
        input_path = await save_upload_file(file, temp_dir, settings.max_upload_mb)
        wav_path = Path(temp_dir) / "audio.wav"

        convert_to_wav(input_path, wav_path)
        speaker_segments = diarize_audio(str(wav_path), selected_speakers)
        speaker_segments = [
            segment
            for segment in speaker_segments
            if segment.end - segment.start >= settings.min_segment_seconds
        ]
        logger.info("Segments pyannote conserves : %s", len(speaker_segments))

        if speaker_segments:
            speaker_segments = merge_close_segments(
                speaker_segments,
                settings.merge_gap_seconds,
            )
            segments = []
            for index, speaker_segment in enumerate(speaker_segments):
                clip_path = Path(temp_dir) / f"speaker_segment_{index}.wav"
                extract_audio_segment(
                    wav_path,
                    clip_path,
                    speaker_segment.start,
                    speaker_segment.end,
                )
                text = transcribe_audio_text(str(clip_path))
                if text:
                    segments.append(speaker_segment.model_copy(update={"text": text}))
        else:
            logger.warning("Aucun segment pyannote detecte, transcription globale utilisee.")
            transcription_segments = transcribe_audio(str(wav_path))
            segments = assign_speakers(transcription_segments, [])

        segments = filter_short_segments(segments, settings.min_segment_seconds)
        segments = merge_close_segments(segments, settings.merge_gap_seconds)
        logger.info("Segments finaux retournes : %s", len(segments))

    if not segments:
        raise HTTPException(
            status_code=422,
            detail="Aucun segment exploitable n'a été détecté dans ce fichier audio.",
        )

    speaker_names = {segment.speaker for segment in segments}
    return TranscriptionResponse(
        filename=filename,
        detected_speakers=len(speaker_names),
        transcript=build_transcript(segments),
        segments=segments,
    )

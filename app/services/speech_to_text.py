from functools import lru_cache
import logging

from fastapi import HTTPException

from app.config import settings
from app.services.diarization import get_device
from app.schemas import Segment


logger = logging.getLogger(__name__)

WHISPER_GENERATE_KWARGS = {
    "language": "fr",
    "task": "transcribe",
    "condition_on_prev_tokens": False,
    "num_beams": 1,
    "do_sample": False,
}


@lru_cache(maxsize=1)
def get_transcription_pipeline():
    """Charge le pipeline Whisper une seule fois, au premier appel."""
    try:
        import torch
        from transformers import pipeline
    except Exception as exc:
        logger.exception("Unable to import transcription dependencies")
        raise HTTPException(
            status_code=500,
            detail=(
                "Impossible de charger transformers ou PyTorch. "
                "Reconstruisez l'image Docker avec des versions compatibles."
            ),
        ) from exc

    device_name = get_device()
    device = 0 if device_name == "cuda" else -1
    dtype = torch.float16 if device_name == "cuda" else torch.float32

    try:
        return pipeline(
            task="automatic-speech-recognition",
            model=settings.whisper_model,
            device=device,
            torch_dtype=dtype,
        )
    except Exception as exc:
        logger.exception("Unable to load Whisper model")
        raise HTTPException(
            status_code=500,
            detail=(
                "Impossible de charger le modèle Whisper. Vérifiez la connexion internet "
                "au premier lancement et l'espace disque disponible."
            ),
        ) from exc


def _segment_from_chunk(chunk: dict, fallback_index: int) -> Segment | None:
    """Convertit un chunk Whisper horodaté en segment interne."""
    timestamp = chunk.get("timestamp") or chunk.get("timestamps")
    text = str(chunk.get("text", "")).strip()
    if not text:
        return None

    if not timestamp or timestamp[0] is None:
        start = float(fallback_index)
        end = start + 0.5
    else:
        start = float(timestamp[0])
        end = float(timestamp[1] if timestamp[1] is not None else start + 0.5)

    return Segment(speaker="UNKNOWN", start=round(start, 3), end=round(end, 3), text=text)


def transcribe_audio(wav_path: str) -> list[Segment]:
    """Transcrit un fichier WAV et retourne des segments horodatés."""
    transcriber = get_transcription_pipeline()
    result = transcriber(
        wav_path,
        return_timestamps=True,
        chunk_length_s=20,
        stride_length_s=2,
        generate_kwargs=WHISPER_GENERATE_KWARGS,
    )

    chunks = result.get("chunks") if isinstance(result, dict) else None
    if chunks:
        segments = [
            segment
            for index, chunk in enumerate(chunks)
            if (segment := _segment_from_chunk(chunk, index)) is not None
        ]
        if segments:
            return segments

    text = result.get("text", "").strip() if isinstance(result, dict) else str(result).strip()
    if not text:
        return []
    return [Segment(speaker="UNKNOWN", start=0.0, end=0.5, text=text)]


def transcribe_audio_text(wav_path: str) -> str:
    """Transcrit un court extrait audio et retourne uniquement le texte."""
    transcriber = get_transcription_pipeline()
    result = transcriber(
        wav_path,
        return_timestamps=False,
        generate_kwargs=WHISPER_GENERATE_KWARGS,
    )

    if isinstance(result, dict):
        return str(result.get("text", "")).strip()
    return str(result).strip()

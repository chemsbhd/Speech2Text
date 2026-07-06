from functools import lru_cache
import logging

from fastapi import HTTPException

from app.config import settings
from app.schemas import Segment


logger = logging.getLogger(__name__)


def get_device() -> str:
    """Retourne cuda si un GPU compatible est disponible, sinon cpu."""
    try:
        import torch

        return "cuda" if torch.cuda.is_available() else "cpu"
    except Exception:
        return "cpu"


@lru_cache(maxsize=1)
def get_diarization_pipeline():
    """Charge le pipeline pyannote une seule fois, au premier appel."""
    if not settings.hf_token:
        raise HTTPException(
            status_code=500,
            detail=(
                "HF_TOKEN est manquant. Créez un token Hugging Face, acceptez les conditions "
                "du modele pyannote, puis ajoutez HF_TOKEN dans le fichier .env."
            ),
        )

    try:
        import torch
        from pyannote.audio import Pipeline
    except Exception as exc:
        logger.exception("Unable to import diarization dependencies")
        raise HTTPException(
            status_code=500,
            detail=(
                "Impossible de charger pyannote.audio ou PyTorch. "
                "Reconstruisez l'image Docker avec des versions compatibles."
            ),
        ) from exc

    try:
        try:
            pipeline = Pipeline.from_pretrained(settings.diarization_model, token=settings.hf_token)
        except TypeError:
            pipeline = Pipeline.from_pretrained(
                settings.diarization_model,
                use_auth_token=settings.hf_token,
            )
        pipeline.to(torch.device(get_device()))
    except Exception as exc:
        logger.exception("Unable to load diarization model")
        raise HTTPException(
            status_code=500,
            detail=(
                "Impossible de charger le modèle de diarisation. Vérifiez le token Hugging Face, "
                "l'acces au modele et la connexion internet au premier lancement."
            ),
        ) from exc

    return pipeline


def diarize_audio(wav_path: str, num_speakers: int | None = None) -> list[Segment]:
    """Détecte les tours de parole et retourne des segments par speaker."""
    pipeline = get_diarization_pipeline()
    kwargs = {"num_speakers": num_speakers} if num_speakers else {}
    diarization_output = pipeline(wav_path, **kwargs)
    diarization = (
        getattr(diarization_output, "exclusive_speaker_diarization", None)
        or getattr(diarization_output, "speaker_diarization", None)
        or diarization_output
    )

    segments: list[Segment] = []
    if hasattr(diarization, "itertracks"):
        for turn, _, speaker in diarization.itertracks(yield_label=True):
            segments.append(
                Segment(
                    speaker=str(speaker),
                    start=round(float(turn.start), 3),
                    end=round(float(turn.end), 3),
                    text="",
                )
            )
        return segments

    for turn, speaker in diarization:
        segments.append(
            Segment(
                speaker=str(speaker),
                start=round(float(turn.start), 3),
                end=round(float(turn.end), 3),
                text="",
            )
        )

    return segments

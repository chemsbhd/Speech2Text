from dataclasses import dataclass
import logging
import os

from dotenv import load_dotenv


load_dotenv()

logger = logging.getLogger(__name__)


def _get_float(name: str, default: float) -> float:
    """Lit un nombre décimal depuis l'environnement avec une valeur par défaut."""
    value = os.getenv(name)
    if value is None or value == "":
        return default
    try:
        return float(value)
    except ValueError:
        logger.warning("Invalid %s=%r, using %s", name, value, default)
        return default


def _get_int(name: str, default: int) -> int:
    """Lit un entier depuis l'environnement avec une valeur par défaut."""
    value = os.getenv(name)
    if value is None or value == "":
        return default
    try:
        return int(value)
    except ValueError:
        logger.warning("Invalid %s=%r, using %s", name, value, default)
        return default


@dataclass(frozen=True)
class Settings:
    """Configuration chargée depuis le fichier .env et les variables d'environnement."""
    hf_token: str | None = os.getenv("HF_TOKEN") or None
    whisper_model: str = os.getenv("WHISPER_MODEL", "bofenghuang/whisper-large-v3-french")
    diarization_model: str = os.getenv(
        "DIARIZATION_MODEL", "pyannote/speaker-diarization-community-1"
    )
    default_num_speakers: int = _get_int("DEFAULT_NUM_SPEAKERS", 2)
    min_segment_seconds: float = _get_float("MIN_SEGMENT_SECONDS", 0.5)
    merge_gap_seconds: float = _get_float("MERGE_GAP_SECONDS", 0.35)
    max_upload_mb: int = _get_int("MAX_UPLOAD_MB", 100)


settings = Settings()

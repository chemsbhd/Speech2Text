import subprocess
import tempfile
from pathlib import Path

from fastapi import HTTPException, UploadFile


ALLOWED_EXTENSIONS = {".wav", ".m4a", ".mp3", ".ogg", ".webm"}
CHUNK_SIZE = 1024 * 1024


def validate_audio_extension(filename: str) -> str:
    """Vérifie que le fichier audio utilise une extension acceptée."""
    suffix = Path(filename).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        allowed = ", ".join(sorted(ALLOWED_EXTENSIONS))
        raise HTTPException(
            status_code=400,
            detail=f"Format audio non autorisé. Formats acceptés : {allowed}.",
        )
    return suffix


async def save_upload_file(
    upload_file: UploadFile,
    temp_dir: str,
    max_upload_mb: int,
) -> Path:
    """Enregistre l'upload dans un dossier temporaire en respectant la limite de taille."""
    suffix = validate_audio_extension(upload_file.filename or "")
    max_bytes = max_upload_mb * 1024 * 1024
    total = 0

    temp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix, dir=temp_dir)
    output_path = Path(temp.name)

    try:
        with temp:
            while chunk := await upload_file.read(CHUNK_SIZE):
                total += len(chunk)
                if total > max_bytes:
                    raise HTTPException(
                        status_code=413,
                        detail=f"Fichier trop volumineux. Taille maximale : {max_upload_mb} Mo.",
                    )
                temp.write(chunk)
    except Exception:
        output_path.unlink(missing_ok=True)
        raise
    finally:
        await upload_file.close()

    return output_path


def convert_to_wav(input_path: Path, output_path: Path) -> Path:
    """Convertit l'audio en WAV mono 16 kHz avec FFmpeg."""
    command = [
        "ffmpeg",
        "-y",
        "-i",
        str(input_path),
        "-ac",
        "1",
        "-ar",
        "16000",
        "-vn",
        str(output_path),
    ]

    try:
        subprocess.run(command, check=True, capture_output=True, text=True)
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=500,
            detail="FFmpeg est introuvable. Installez FFmpeg ou utilisez Docker.",
        ) from exc
    except subprocess.CalledProcessError as exc:
        message = exc.stderr.strip() or "Conversion audio impossible."
        raise HTTPException(status_code=422, detail=message) from exc

    return output_path


def extract_audio_segment(input_path: Path, output_path: Path, start: float, end: float) -> Path:
    """Extrait un passage audio en conservant le format WAV mono 16 kHz."""
    command = [
        "ffmpeg",
        "-y",
        "-ss",
        f"{start:.3f}",
        "-to",
        f"{end:.3f}",
        "-i",
        str(input_path),
        "-ac",
        "1",
        "-ar",
        "16000",
        "-vn",
        str(output_path),
    ]

    try:
        subprocess.run(command, check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as exc:
        message = exc.stderr.strip() or "Extraction d'un segment audio impossible."
        raise HTTPException(status_code=422, detail=message) from exc

    return output_path

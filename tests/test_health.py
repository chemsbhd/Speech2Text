from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_health_returns_project_status():
    response = client.get("/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["device"] in {"cpu", "cuda"}
    assert payload["whisper_model"]
    assert payload["diarization_model"]


def test_invalid_audio_extension_is_rejected():
    response = client.post(
        "/transcribe",
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )

    assert response.status_code == 400
    assert "Format audio non autorisé" in response.json()["detail"]

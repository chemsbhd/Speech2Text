# Conversation Transcriber

Projet étudiant de transcription de conversations en français avec séparation des locuteurs.

L'application permet d'importer un fichier audio, de choisir le nombre de speakers ou de laisser la détection automatique, puis de récupérer une transcription structurée au format texte ou JSON.

> Capture d'écran à ajouter plus tard : `docs/screenshot.png`

## Fonctionnalités

- Upload de fichiers audio WAV, M4A, MP3, OGG et WEBM.
- Conversion automatique en WAV mono 16 kHz avec FFmpeg.
- Détection des locuteurs avec `pyannote.audio`.
- Transcription française avec Whisper via `transformers`.
- Affichage des interventions avec speaker, début, fin et texte.
- Copie de la transcription.
- Téléchargement du résultat en TXT ou JSON.
- API FastAPI simple avec `/health` et `/transcribe`.

## Stack

- Python
- FastAPI
- Whisper / Transformers
- pyannote.audio
- PyTorch / TorchAudio
- FFmpeg
- HTML, CSS et JavaScript sans framework frontend
- Docker Compose
- pytest

## Pipeline

```text
Fichier audio
    ↓
Conversion WAV mono 16 kHz
    ↓
Détection des locuteurs avec pyannote
    ↓
Transcription avec Whisper
    ↓
Conversation structurée avec speakers
```

## Structure

```text
conversation-transcriber/
├── app/
│   ├── main.py
│   ├── config.py
│   ├── schemas.py
│   ├── services/
│   │   ├── audio.py
│   │   ├── speech_to_text.py
│   │   ├── diarization.py
│   │   └── segments.py
│   └── static/
│       ├── index.html
│       ├── style.css
│       └── app.js
├── tests/
│   ├── test_health.py
│   └── test_segments.py
├── Dockerfile
├── Dockerfile.cuda
├── Dockerfile.amd
├── compose.yaml
├── compose.gpu.yaml
├── compose.amd.yaml
├── requirements.txt
├── requirements.cpu.txt
├── requirements.cuda.txt
├── requirements.amd.txt
├── .env.example
├── .gitignore
├── LICENSE
└── README.md
```

## Prérequis

- Docker et Docker Compose.
- Un compte Hugging Face.
- Un token Hugging Face avec accès au modèle de diarisation.
- Pour le GPU AMD : un hôte Linux compatible ROCm, les pilotes AMD/ROCm et une carte supportée.
- Pour le GPU NVIDIA : une carte NVIDIA compatible, les pilotes NVIDIA et le NVIDIA Container Toolkit.

Le premier lancement peut être long, car les modèles sont téléchargés dans le cache Hugging Face.

### Note pour AMD Radeon RX 9070 XT

La Radeon RX 9070 XT utilise ROCm, pas CUDA. D'après la documentation AMD actuelle, elle est listée comme GPU Radeon supporté par ROCm avec l'architecture RDNA4 et la cible `gfx1201`.

Pour profiter du GPU avec Docker, le chemin le plus réaliste est un hôte Linux avec ROCm configuré. Sous Windows avec Docker Desktop, l'accès direct à un GPU AMD dans un conteneur Linux est plus limité : le projet peut toujours tourner en CPU, mais l'accélération GPU AMD demandera généralement Linux natif ou un environnement ROCm compatible.

## Configuration

Copier l'exemple de configuration :

```bash
cp .env.example .env
```

Puis renseigner `HF_TOKEN` dans `.env`.

```dotenv
HF_TOKEN=

WHISPER_MODEL=bofenghuang/whisper-large-v3-french
DIARIZATION_MODEL=pyannote/speaker-diarization-community-1

DEFAULT_NUM_SPEAKERS=2
MIN_SEGMENT_SECONDS=0.5
MERGE_GAP_SECONDS=0.35
MAX_UPLOAD_MB=100
```

Le token Hugging Face reste uniquement côté backend. Il ne doit jamais être commité.

## Token Hugging Face

1. Créer un compte sur [Hugging Face](https://huggingface.co/).
2. Créer un token depuis [les paramètres de tokens](https://huggingface.co/settings/tokens).
3. Ouvrir la page du modèle [pyannote/speaker-diarization-community-1](https://huggingface.co/pyannote/speaker-diarization-community-1).
4. Accepter les conditions d'accès du modèle.
5. Ajouter le token dans le fichier `.env`.

Sans token, `/health` fonctionne, mais `/transcribe` renvoie un message explicite.

## Lancement avec Docker

Lancement standard en CPU, recommandé sur Windows :

```bash
docker compose up --build
```

Lancement avec GPU AMD ROCm, recommandé pour une Radeon RX 9070 XT sur Linux :

```bash
docker compose -f compose.yaml -f compose.amd.yaml up --build
```

Lancement avec GPU NVIDIA CUDA :

```bash
docker compose -f compose.yaml -f compose.gpu.yaml up --build
```

Le fichier `Dockerfile` est volontairement CPU. Les images GPU sont séparées dans `Dockerfile.cuda` et `Dockerfile.amd` pour éviter d'installer CUDA par erreur sur une machine AMD.

L'interface web est disponible à l'adresse :

```text
http://localhost:8000
```

## Utilisation

1. Ouvrir `http://localhost:8000`.
2. Sélectionner un fichier audio.
3. Choisir le nombre de speakers ou sélectionner la détection automatique.
4. Cliquer sur `Transcrire`.
5. Copier la transcription ou télécharger le TXT / JSON.

## API

### `GET /health`

Exemple de réponse :

```json
{
  "status": "ok",
  "device": "cuda",
  "whisper_model": "bofenghuang/whisper-large-v3-french",
  "diarization_model": "pyannote/speaker-diarization-community-1"
}
```

### `POST /transcribe`

Paramètres :

- `file` : fichier audio.
- `num_speakers` : nombre optionnel de speakers.

Exemple de réponse :

```json
{
  "filename": "conversation.m4a",
  "detected_speakers": 2,
  "transcript": "SPEAKER_00 [0.20s - 3.70s]: Bonjour, comment allez-vous ?",
  "segments": [
    {
      "speaker": "SPEAKER_00",
      "start": 0.2,
      "end": 3.7,
      "text": "Bonjour, comment allez-vous ?"
    }
  ]
}
```

## Tests

Les tests évitent de télécharger Whisper ou pyannote. Ils vérifient les routes légères et le post-traitement des segments.

```bash
pytest
```

Tests couverts :

- `/health` répond correctement.
- Une extension non autorisée est refusée.
- Les segments trop courts sont filtrés.
- Les segments proches du même speaker sont fusionnés.

## Modèles et licences

- Whisper français : [bofenghuang/whisper-large-v3-french](https://huggingface.co/bofenghuang/whisper-large-v3-french), licence MIT indiquée sur la model card.
- Diarisation : [pyannote/speaker-diarization-community-1](https://huggingface.co/pyannote/speaker-diarization-community-1), licence CC-BY-4.0 indiquée sur la model card.
- PyTorch CUDA : installation CUDA 12.8 documentée sur [pytorch.org](https://pytorch.org/get-started/previous-versions/).
- PyTorch ROCm : installation ROCm documentée par [AMD ROCm](https://rocm.docs.amd.com/projects/install-on-linux/en/latest/install/3rd-party/pytorch-install.html).
- Support RX 9070 XT : table des GPU supportés dans la documentation [ROCm Linux system requirements](https://rocm.docs.amd.com/projects/install-on-linux/en/latest/reference/system-requirements.html).

Avant publication, il est conseillé de relire les model cards pour vérifier les conditions d'utilisation les plus récentes.

## Limites connues

- La transcription peut contenir des erreurs, surtout avec du bruit ou des accents marqués.
- La séparation des speakers peut se tromper lorsque les voix sont proches.
- Les passages où plusieurs personnes parlent en même temps restent difficiles.
- Un GPU est fortement recommandé pour de bonnes performances.
- Sur AMD Radeon, l'accélération dépend de ROCm et fonctionne surtout dans un environnement Linux compatible.
- Le premier lancement télécharge des modèles volumineux.
- Le projet ne doit pas être présenté comme une application médicale.

## Avant le push GitHub

1. Vérifier que `.env` n'est pas suivi par Git.
2. Ajouter une capture d'écran dans le README.
3. Tester une transcription réelle avec un petit fichier audio.
4. Si la machine utilise une RX 9070 XT, tester le mode `compose.amd.yaml` sur Linux ROCm.
5. Relire les licences et conditions d'accès des modèles.
6. Faire un commit clair avec les fichiers du projet.

const form = document.querySelector("#transcribe-form");
const fileInput = document.querySelector("#audio-file");
const fileLabel = document.querySelector("#file-label");
const audioPreview = document.querySelector("#audio-preview");
const statusText = document.querySelector("#status");
const submitButton = document.querySelector("#submit-button");
const segmentsContainer = document.querySelector("#segments");
const resultMeta = document.querySelector("#result-meta");
const copyButton = document.querySelector("#copy-button");
const txtButton = document.querySelector("#txt-button");
const jsonButton = document.querySelector("#json-button");

const speakerColors = [
  "var(--speaker-0)",
  "var(--speaker-1)",
  "var(--speaker-2)",
  "var(--speaker-3)",
  "var(--speaker-4)",
  "var(--speaker-5)",
];

let lastResult = null;
let previewUrl = null;

function setStatus(message, isError = false) {
  statusText.textContent = message;
  statusText.classList.toggle("error", isError);
}

function setActionsEnabled(enabled) {
  copyButton.disabled = !enabled;
  txtButton.disabled = !enabled;
  jsonButton.disabled = !enabled;
}

function formatTime(seconds) {
  const minutes = Math.floor(seconds / 60);
  const rest = (seconds % 60).toFixed(1).padStart(4, "0");
  return `${minutes}:${rest}`;
}

function speakerColor(speaker) {
  const match = speaker.match(/\d+$/);
  const index = match ? Number(match[0]) : 0;
  return speakerColors[index % speakerColors.length];
}

function speakerOptions(result) {
  const speakers = new Set(result.segments.map((segment) => segment.speaker));
  const minimum = Math.max(result.detected_speakers || 2, 2);
  for (let index = 0; index < minimum; index += 1) {
    speakers.add(`SPEAKER_${String(index).padStart(2, "0")}`);
  }
  return [...speakers].sort();
}

function rebuildTranscript(result) {
  result.detected_speakers = new Set(result.segments.map((segment) => segment.speaker)).size;
  result.transcript = result.segments
    .map(
      (segment) =>
        `${segment.speaker} [${segment.start.toFixed(2)}s - ${segment.end.toFixed(2)}s]: ${segment.text}`,
    )
    .join("\n");
  resultMeta.textContent = `${result.detected_speakers} speaker(s) détecté(s), ${result.segments.length} segment(s).`;
}

function renderSegments(result) {
  segmentsContainer.innerHTML = "";
  const options = speakerOptions(result);

  result.segments.forEach((segment, index) => {
    const item = document.createElement("article");
    item.className = "segment";
    item.style.setProperty("--speaker-color", speakerColor(segment.speaker));

    const header = document.createElement("div");
    header.className = "segment-header";

    const speaker = document.createElement("select");
    speaker.className = "speaker speaker-select";
    speaker.setAttribute("aria-label", "Speaker du segment");
    options.forEach((speakerName) => {
      const option = document.createElement("option");
      option.value = speakerName;
      option.textContent = speakerName;
      option.selected = speakerName === segment.speaker;
      speaker.append(option);
    });
    speaker.addEventListener("change", () => {
      segment.speaker = speaker.value;
      item.style.setProperty("--speaker-color", speakerColor(segment.speaker));
      rebuildTranscript(result);
    });

    const time = document.createElement("span");
    time.textContent = `${formatTime(segment.start)} - ${formatTime(segment.end)}`;

    const text = document.createElement("p");
    text.textContent = segment.text;

    header.append(speaker, time);
    item.append(header, text);
    segmentsContainer.append(item);
  });
}

function downloadFile(filename, content, type) {
  const blob = new Blob([content], { type });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}

async function readResponse(response) {
  const contentType = response.headers.get("content-type") || "";
  const body = await response.text();

  if (contentType.includes("application/json") && body) {
    try {
      return JSON.parse(body);
    } catch {
      throw new Error("Le serveur a renvoyé une réponse JSON invalide.");
    }
  }

  if (!response.ok) {
    throw new Error(body || `Erreur serveur ${response.status}.`);
  }

  throw new Error("Le serveur n'a pas renvoyé de JSON exploitable.");
}

fileInput.addEventListener("change", () => {
  const file = fileInput.files[0];
  if (!file) {
    return;
  }

  fileLabel.textContent = file.name;
  if (previewUrl) {
    URL.revokeObjectURL(previewUrl);
  }
  previewUrl = URL.createObjectURL(file);
  audioPreview.src = previewUrl;
  audioPreview.hidden = false;
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const file = fileInput.files[0];
  if (!file) {
    setStatus("Sélectionnez un fichier audio.", true);
    return;
  }

  const data = new FormData(form);
  if (!data.get("num_speakers")) {
    data.delete("num_speakers");
  }

  submitButton.disabled = true;
  setActionsEnabled(false);
  setStatus("Transcription en cours...");
  segmentsContainer.innerHTML = "";
  resultMeta.textContent = "Traitement du fichier audio.";

  try {
    const response = await fetch("/transcribe", {
      method: "POST",
      body: data,
    });
    const payload = await readResponse(response);

    if (!response.ok) {
      throw new Error(payload.detail || "La transcription a échoué.");
    }

    lastResult = payload;
    renderSegments(payload);
    resultMeta.textContent = `${payload.detected_speakers} speaker(s) détecté(s), ${payload.segments.length} segment(s).`;
    setActionsEnabled(true);
    setStatus("Transcription terminée.");
  } catch (error) {
    lastResult = null;
    setStatus(error.message, true);
    resultMeta.textContent = "Aucune transcription disponible.";
  } finally {
    submitButton.disabled = false;
  }
});

copyButton.addEventListener("click", async () => {
  if (!lastResult) {
    return;
  }
  await navigator.clipboard.writeText(lastResult.transcript);
  setStatus("Transcription copiée.");
});

txtButton.addEventListener("click", () => {
  if (!lastResult) {
    return;
  }
  downloadFile("transcription.txt", lastResult.transcript, "text/plain;charset=utf-8");
});

jsonButton.addEventListener("click", () => {
  if (!lastResult) {
    return;
  }
  downloadFile(
    "transcription.json",
    JSON.stringify(lastResult, null, 2),
    "application/json;charset=utf-8",
  );
});

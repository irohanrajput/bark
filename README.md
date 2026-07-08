# Bark

Real-time voice AI platform — speak in the browser, watch live transcripts stream back. Built as a deep dive into production voice pipelines: streaming audio, VAD, STT, and per-stage observability.

## How it works

```mermaid
flowchart LR
    A["🎤 browser mic"] -->|"256 ms PCM chunks<br/>WebSocket"| B["FastAPI server"]
    B --> C["VAD<br/>(energy + silence)"]
    C -->|"utterance audio"| D["faster-whisper"]
    D -->|"partial + final<br/>transcripts"| E["live UI stream"]
```

Partials re-transcribe the growing utterance every ~1 s; a final fires after 700 ms of silence. Confidence comes from the model's log-probs. Every stage emits timing telemetry through one uniform log format.

## Aim

Build every layer of a production voice-AI system — each component followed by its own eval:

- [x] **0 — Spine**: FastAPI, config, structured logging, timing telemetry
- [x] **1 — Audio + transcription**: mic → PCM → WebSocket → VAD → faster-whisper
- [ ] **2 — STT eval**: WER/CER on LibriSpeech
- [ ] **3 — LLM + tool calling**: hand-rolled agent loop
- [ ] **4 — Agent eval**: tool-selection accuracy, LLM-as-judge
- [ ] **5 — RAG**: embeddings + Qdrant
- [ ] **6 — RAG eval**: context precision/recall, faithfulness
- [ ] **7 — Memory**: short-term + semantic long-term

## Setup

```bash
cp .env.example .env
poetry install
poetry run uvicorn app.main:app --reload --port 8000
```

Open http://127.0.0.1:8000, click 🎤, talk. First run downloads the `base.en` model (~140 MB).

## API

- `POST /stt/transcribe` — audio file → transcript
- `WS /stt/ws` — stream 16 kHz int16 PCM → `partial` / `final` messages

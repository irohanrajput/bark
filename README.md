# Bark

A voice-first, AI-native platform built as a deep-dive **learning project**: streaming speech-to-text, an agentic LLM loop, retrieval, and memory — with **evaluation and observability wired into every stage**.

Not a product — a hands-on reference for how production voice-AI systems are actually built, measured, and observed.

## Stack

- **Backend:** FastAPI (async) + WebSockets
- **STT:** faster-whisper (CTranslate2, CPU) behind a provider interface
- **VAD:** energy-based (RMS + silence hangover)
- **Config / logs:** pydantic-settings, structlog (JSON) + a `@timed` telemetry decorator
- **Frontend:** one page — mic button + text bar, no build step

## Quickstart

```bash
cp .env.example .env
poetry install
poetry run uvicorn app.main:app --reload --port 8000
```

Open **http://127.0.0.1:8000** in Chrome, click 🎤, talk, then pause — you'll see live partial transcripts, then a final one. (Browse to the served URL; don't open `index.html` as a file — relative WS/API paths need a real host.)

First run downloads the `base.en` Whisper model (~140 MB).

## API

- `POST /stt/transcribe` — upload audio (any format) → `Transcript`
- `WS /stt/ws` — stream 16 kHz int16 PCM → `partial` / `final` messages
- `GET /health`, `GET /docs`

## Roadmap

Phases are logical and dependency-ordered. The rhythm: build a component, then immediately build its eval.

**Core**
- [x] **0 — Spine** — FastAPI, config, structured logging, timing decorator, web page
- [x] **1 — Audio + transcription** — mic → PCM → WS → VAD → faster-whisper → partial/final
- [ ] **2 — STT eval** — WER/CER scorers, LibriSpeech dataset, runner, report
- [ ] **3 — LLM + tool calling** — transcript → LLM → hand-rolled tool loop (calculator, weather)
- [ ] **4 — Agent / tool eval** — tool-selection accuracy, LLM-as-judge for correctness + hallucination
- [ ] **5 — RAG** — embeddings + Qdrant, chunk → embed → retrieve → inject
- [ ] **6 — RAG eval** — context precision/recall, faithfulness, answer relevance
- [ ] **7 — Memory** — short-term buffer + semantic/long-term (reuses the RAG stack)

**Deferred**
- [ ] 8 — Observability + experiments (Langfuse, OTel, Prometheus/Grafana)
- [ ] 9 — LangGraph refactor
- [ ] 10 — TTS + full voice loop
- [ ] 11 — Reliability, multi-provider, benchmarking

## V1 scope

No desktop app (web page instead). No LangGraph (hand-rolled tool loop). One provider per layer, behind an interface. Storage-light to start (SQLite / in-memory); add Postgres + Qdrant when the data needs it.

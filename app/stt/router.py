import asyncio
import io
import logging

import numpy as np
from fastapi import APIRouter, Depends, UploadFile, WebSocket, WebSocketDisconnect
from faster_whisper.audio import decode_audio

from app.config import settings
from app.stt.schema import FinalTranscript, PartialTranscript, Transcript
from app.stt.service import STTProvider, get_stt_provider
from app.stt.vad import Utterance
from app.telemetry import timed

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/stt", tags=["stt"])

SAMPLE_RATE = 16000
PARTIAL_EVERY = SAMPLE_RATE  # ~1s of new speech between partial updates


# --- file upload: the simple, testable path (also reused by Phase 2 eval) ---


@router.post("/transcribe", response_model=Transcript)
async def transcribe(
    file: UploadFile,
    provider: STTProvider = Depends(get_stt_provider),
) -> Transcript:
    raw = await file.read()
    # decode_audio (PyAV) reads any format and resamples to 16 kHz mono float32.
    audio = await asyncio.to_thread(decode_audio, io.BytesIO(raw), SAMPLE_RATE)
    return await run_stt(provider, audio)


# --- live streaming: browser sends 16 kHz int16 PCM frames as binary ---


@router.websocket("/ws")
async def stream(ws: WebSocket) -> None:
    await ws.accept()
    provider = get_stt_provider()
    utt = Utterance(
        sample_rate=SAMPLE_RATE,
        threshold=settings.vad_threshold,
        silence_ms=settings.vad_silence_ms,
        min_speech_ms=settings.vad_min_speech_ms,
    )
    samples = 0
    last_partial = 0
    logger.info("stt_ws_connected")
    try:
        while True:
            frame = _to_float(await ws.receive_bytes())
            samples += frame.size
            done = utt.add(frame)
            if done is not None:
                t = await run_stt(provider, done)
                await ws.send_json(
                    FinalTranscript(
                        text=t.text,
                        confidence=t.confidence,
                        language=t.language,
                        duration=t.duration,
                        model=t.model,
                    ).model_dump()
                )
                last_partial = samples
            elif utt.started and samples - last_partial >= PARTIAL_EVERY:
                p = await provider.transcribe(utt.current(), SAMPLE_RATE)
                await ws.send_json(
                    PartialTranscript(text=p.text, confidence=p.confidence).model_dump()
                )
                last_partial = samples
    except WebSocketDisconnect:
        logger.info("stt_ws_disconnected")


@timed("stt")
async def run_stt(provider: STTProvider, audio: np.ndarray) -> Transcript:
    return await provider.transcribe(audio, SAMPLE_RATE)


def _to_float(data: bytes) -> np.ndarray:
    """int16 little-endian PCM bytes -> float32 in [-1, 1]."""
    return np.frombuffer(data, dtype=np.int16).astype(np.float32) / 32768.0

from __future__ import annotations

import asyncio
from functools import lru_cache
from typing import Protocol, runtime_checkable

import numpy as np
from faster_whisper import WhisperModel

from app.config import settings
from app.stt.schema import Transcript, TranscriptSegment


@runtime_checkable
class STTProvider(Protocol):
    """Contract every speech-to-text backend implements.

    audio: mono PCM as float32 in [-1.0, 1.0]. sample_rate: e.g. 16000.
    Async so network providers (Deepgram) and local CPU ones (faster-whisper,
    which offloads to a thread) share one interface.
    """

    async def transcribe(self, audio: np.ndarray, sample_rate: int) -> Transcript: ...


class FasterWhisperProvider:
    def __init__(self, model: str, device: str, compute_type: str) -> None:
        self._name = model
        self._model = WhisperModel(model, device=device, compute_type=compute_type)

    async def transcribe(self, audio: np.ndarray, sample_rate: int) -> Transcript:
        if sample_rate != 16000:
            raise ValueError(f"faster-whisper expects 16 kHz audio, got {sample_rate}")
        return await asyncio.to_thread(self._transcribe, audio)

    def _transcribe(self, audio: np.ndarray) -> Transcript:
        # .transcribe() returns a generator; iterating it is where the CPU work
        # happens, so we consume it here — inside the worker thread.
        segments, info = self._model.transcribe(audio, language="en", beam_size=5)
        parts: list[TranscriptSegment] = [
            TranscriptSegment(
                text=s.text.strip(),
                start=s.start,
                end=s.end,
                confidence=_confidence(s.avg_logprob),
            )
            for s in segments
        ]
        text = " ".join(p.text for p in parts).strip()
        conf = sum(p.confidence for p in parts) / len(parts) if parts else 0.0
        return Transcript(
            text=text,
            language=info.language,
            confidence=conf,
            duration=info.duration,
            model=self._name,
            segments=parts,
        )


def _confidence(avg_logprob: float) -> float:
    # Whisper gives a per-segment average log-probability (<= 0). exp() maps it
    # back to a 0-1 "how sure" score: -0.2 -> 0.82, -1.0 -> 0.37.
    return max(0.0, min(1.0, float(np.exp(avg_logprob))))


@lru_cache
def get_stt_provider() -> FasterWhisperProvider:
    return FasterWhisperProvider(
        settings.stt_model, settings.stt_device, settings.stt_compute_type
    )

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    import numpy as np

from app.stt.schema import Transcript


@runtime_checkable
class STTProvider(Protocol):
    """Contract every speech-to-text backend implements.

    audio: mono PCM as float32 in [-1.0, 1.0]. sample_rate: e.g. 16000.
    Async so network providers (Deepgram) and local CPU ones (faster-whisper,
    which offloads to a thread) share one interface.
    """

    async def transcribe(self, audio: np.ndarray, sample_rate: int) -> Transcript: ...

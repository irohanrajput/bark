"""Dead-simple energy-based voice activity detection.

Not as robust as a neural VAD (Silero), but zero extra deps and easy to read:
a frame counts as speech when its RMS energy clears a threshold. `Utterance`
collects speech frames and closes the utterance once it hears enough trailing
silence — that's the "they stopped talking, transcribe now" signal.
"""

from __future__ import annotations

import numpy as np


def rms(frame: np.ndarray) -> float:
    if frame.size == 0:
        return 0.0
    return float(np.sqrt(np.mean(frame**2)))


def is_speech(frame: np.ndarray, threshold: float) -> bool:
    return rms(frame) >= threshold


class Utterance:
    """Accumulates speech; returns the finished audio when silence closes it."""

    def __init__(
        self,
        sample_rate: int = 16000,
        threshold: float = 0.01,
        silence_ms: int = 700,
        min_speech_ms: int = 300,
    ) -> None:
        self.threshold = threshold
        self._silence_needed = int(silence_ms / 1000 * sample_rate)
        self._min_speech = int(min_speech_ms / 1000 * sample_rate)
        self._reset()

    @property
    def started(self) -> bool:
        return self._started

    def current(self) -> np.ndarray | None:
        return np.concatenate(self._buf) if self._buf else None

    def add(self, frame: np.ndarray) -> np.ndarray | None:
        """Feed one frame. Returns the utterance audio when it ends, else None."""
        if is_speech(frame, self.threshold):
            self._started = True
            self._trailing_silence = 0
            self._speech_samples += frame.size
            self._buf.append(frame)
        elif self._started:
            self._trailing_silence += frame.size
            self._buf.append(frame)  # keep trailing silence — Whisper likes the context
            if self._trailing_silence >= self._silence_needed:
                return self._flush()
        return None

    def _flush(self) -> np.ndarray | None:
        audio = self.current()
        enough_speech = self._speech_samples >= self._min_speech
        self._reset()
        return audio if (audio is not None and enough_speech) else None

    def _reset(self) -> None:
        self._buf: list[np.ndarray] = []
        self._speech_samples = 0
        self._trailing_silence = 0
        self._started = False

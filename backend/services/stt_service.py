"""
Speech-to-Text Service using OpenAI Whisper (local inference).

Features:
- Singleton model loading with lazy initialization
- Support for tiny / base / small / medium / large models
- Silence detection before transcription
- Confidence score extraction from Whisper segment data
- Async-friendly (offloads blocking inference to thread pool)
"""

from __future__ import annotations

import asyncio
import io
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import Any

import numpy as np

from utils.audio import is_silent, get_audio_duration_ms
from utils.logger import get_logger

log = get_logger(__name__)

# Thread pool dedicated to Whisper inference (CPU-bound)
_WHISPER_EXECUTOR = ThreadPoolExecutor(max_workers=2, thread_name_prefix="whisper")


@dataclass
class TranscriptionResult:
    text: str
    confidence: float          # 0.0 – 1.0 (from avg log-prob)
    language: str | None
    latency_ms: float
    segments: list[dict[str, Any]]
    is_empty: bool = False


class STTService:
    """
    Singleton Whisper STT service.

    The Whisper model is loaded once on first use (lazy) and reused
    across requests. Thread-safe for concurrent inference.
    """

    def __init__(
        self,
        model_name: str = "base",
        device: str = "cpu",
        language: str | None = None,
        silence_threshold: float = 0.01,
        min_duration_ms: float = 300.0,
    ) -> None:
        self._model_name = model_name
        self._device = device
        self._language = language
        self._silence_threshold = silence_threshold
        self._min_duration_ms = min_duration_ms

        self._model: Any = None  # whisper.Whisper
        self._model_lock = asyncio.Lock()
        self._is_loaded = False
        self._load_error: str | None = None

        log.info(
            "STTService initialized (model={}, device={})",
            model_name,
            device,
        )

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    async def load_model(self) -> None:
        """
        Load the Whisper model into memory.

        Call this at startup to pre-warm the model. If not called,
        the model will be loaded lazily on first transcription request.
        """
        async with self._model_lock:
            if self._is_loaded:
                return
            await asyncio.get_event_loop().run_in_executor(
                _WHISPER_EXECUTOR, self._load_model_sync
            )

    def _load_model_sync(self) -> None:
        """Blocking model load — runs in thread pool."""
        import whisper  # openai-whisper package

        log.info("Loading Whisper model '{}' on {}...", self._model_name, self._device)
        t0 = time.perf_counter()

        try:
            device = self._device
            if device == "auto":
                try:
                    import torch
                    device = "cuda" if torch.cuda.is_available() else "cpu"
                except ImportError:
                    device = "cpu"

            self._model = whisper.load_model(self._model_name, device=device)
            elapsed = (time.perf_counter() - t0) * 1000
            self._is_loaded = True
            log.info(
                "Whisper model '{}' loaded in {:.0f}ms on {}",
                self._model_name,
                elapsed,
                device,
            )
        except Exception as exc:
            self._load_error = str(exc)
            log.error("Failed to load Whisper model: {}", exc)
            raise

    async def ensure_loaded(self) -> None:
        """Ensure model is loaded before transcribing."""
        if not self._is_loaded:
            await self.load_model()

    @property
    def is_ready(self) -> bool:
        return self._is_loaded and self._model is not None

    @property
    def model_name(self) -> str:
        return self._model_name

    # ------------------------------------------------------------------
    # Transcription
    # ------------------------------------------------------------------

    async def transcribe(
        self,
        wav_bytes: bytes,
        language: str | None = None,
    ) -> TranscriptionResult:
        """
        Transcribe WAV audio bytes to text using Whisper.

        Args:
            wav_bytes: 16 kHz mono WAV audio bytes.
            language: Override language code (e.g. "en", "hi"). None = auto.

        Returns:
            TranscriptionResult with text, confidence, language, latency.

        Raises:
            RuntimeError: If model is not loaded or transcription fails.
        """
        t0 = time.perf_counter()

        # --- Pre-checks ---
        if not wav_bytes:
            return TranscriptionResult(
                text="",
                confidence=0.0,
                language=None,
                latency_ms=0.0,
                segments=[],
                is_empty=True,
            )

        # Check duration
        duration_ms = get_audio_duration_ms(wav_bytes)
        if duration_ms < self._min_duration_ms:
            log.debug(
                "Audio too short ({:.0f}ms < {:.0f}ms), skipping",
                duration_ms,
                self._min_duration_ms,
            )
            return TranscriptionResult(
                text="",
                confidence=0.0,
                language=None,
                latency_ms=(time.perf_counter() - t0) * 1000,
                segments=[],
                is_empty=True,
            )

        # Check silence
        if is_silent(wav_bytes, threshold=self._silence_threshold):
            log.debug("Silent audio detected, skipping transcription")
            return TranscriptionResult(
                text="",
                confidence=0.0,
                language=None,
                latency_ms=(time.perf_counter() - t0) * 1000,
                segments=[],
                is_empty=True,
            )

        # Ensure model is loaded
        await self.ensure_loaded()

        # Run blocking inference in thread pool
        lang = language or self._language
        try:
            result = await asyncio.get_event_loop().run_in_executor(
                _WHISPER_EXECUTOR,
                lambda: self._transcribe_sync(wav_bytes, lang),
            )
        except Exception as exc:
            log.error("Whisper transcription failed: {}", exc)
            raise RuntimeError(f"Transcription failed: {exc}") from exc

        latency_ms = (time.perf_counter() - t0) * 1000

        text = result.get("text", "").strip()
        segments = result.get("segments", [])
        detected_lang = result.get("language")

        # Extract confidence from segment average log-probabilities
        confidence = self._compute_confidence(segments)

        log.info(
            "Transcribed {:.0f}ms audio → '{}' (lang={}, conf={:.2f}, latency={:.0f}ms)",
            duration_ms,
            text[:60] + ("..." if len(text) > 60 else ""),
            detected_lang,
            confidence,
            latency_ms,
        )

        return TranscriptionResult(
            text=text,
            confidence=confidence,
            language=detected_lang,
            latency_ms=latency_ms,
            segments=segments,
            is_empty=len(text) == 0,
        )

    def _transcribe_sync(
        self,
        wav_bytes: bytes,
        language: str | None,
    ) -> dict[str, Any]:
        """Blocking Whisper inference — runs in thread pool."""
        import whisper

        # Whisper expects a float32 numpy array at 16 kHz
        audio_array = self._wav_bytes_to_float32(wav_bytes)

        options: dict[str, Any] = {
            "fp16": False,  # Disable FP16 for CPU compatibility
            "verbose": False,
        }
        if language:
            options["language"] = language

        result = self._model.transcribe(audio_array, **options)
        return result

    @staticmethod
    def _wav_bytes_to_float32(wav_bytes: bytes) -> np.ndarray:
        """Convert WAV bytes to float32 numpy array for Whisper."""
        import wave
        import io

        buf = io.BytesIO(wav_bytes)
        with wave.open(buf, "rb") as wf:
            sampwidth = wf.getsampwidth()
            nchannels = wf.getnchannels()
            nframes = wf.getnframes()
            raw = wf.readframes(nframes)

        if sampwidth == 2:
            samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
        elif sampwidth == 4:
            samples = np.frombuffer(raw, dtype=np.int32).astype(np.float32) / 2147483648.0
        elif sampwidth == 1:
            samples = (
                np.frombuffer(raw, dtype=np.uint8).astype(np.float32) - 128.0
            ) / 128.0
        else:
            raise ValueError(f"Unsupported WAV sample width: {sampwidth}")

        # If stereo, average channels
        if nchannels > 1:
            samples = samples.reshape(-1, nchannels).mean(axis=1)

        return samples

    @staticmethod
    def _compute_confidence(segments: list[dict[str, Any]]) -> float:
        """
        Compute a confidence score [0, 1] from Whisper segment log-probs.

        Whisper's avg_logprob is typically in [-1.5, 0]. We convert to [0, 1]:
            confidence = exp(avg_logprob)
        We clip to [0, 1] and average across segments.
        """
        if not segments:
            return 0.5  # Unknown

        log_probs = [
            s.get("avg_logprob", -1.0)
            for s in segments
            if "avg_logprob" in s
        ]
        if not log_probs:
            return 0.5

        avg_logprob = sum(log_probs) / len(log_probs)
        # Convert log-prob to probability, clamp [0, 1]
        confidence = float(min(1.0, max(0.0, np.exp(avg_logprob))))
        return round(confidence, 4)

    async def get_status(self) -> dict[str, Any]:
        """Return current service status for health checks."""
        return {
            "loaded": self._is_loaded,
            "model": self._model_name,
            "device": self._device,
            "error": self._load_error,
        }

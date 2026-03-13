"""
Text-to-Speech Service using edge-tts (Microsoft Edge TTS, free).

Features:
- Async synthesis with streaming support
- Multiple neural voices (EN, HI)
- Long-text chunking with sentence-aware splitting
- In-memory synthesis (no temp files)
- Voice listing / discovery
"""

from __future__ import annotations

import asyncio
import io
import time
from dataclasses import dataclass, field
from typing import Any

import edge_tts

from models.schemas import VoiceInfo
from utils.audio import split_text_for_tts
from utils.logger import get_logger

log = get_logger(__name__)

# ---------------------------------------------------------------------------
# Supported voices catalog
# ---------------------------------------------------------------------------

SUPPORTED_VOICES: list[dict[str, Any]] = [
    {
        "id": "en-US-GuyNeural",
        "name": "Guy",
        "language": "English",
        "gender": "Male",
        "locale": "en-US",
        "sample_rate": 24000,
        "description": "Friendly American male voice — great for general conversation",
    },
    {
        "id": "en-US-AriaNeural",
        "name": "Aria",
        "language": "English",
        "gender": "Female",
        "locale": "en-US",
        "sample_rate": 24000,
        "description": "Natural American female voice — warm and clear",
    },
    {
        "id": "en-GB-RyanNeural",
        "name": "Ryan",
        "language": "English",
        "gender": "Male",
        "locale": "en-GB",
        "sample_rate": 24000,
        "description": "British male voice — professional and articulate",
    },
    {
        "id": "en-GB-SoniaNeural",
        "name": "Sonia",
        "language": "English",
        "gender": "Female",
        "locale": "en-GB",
        "sample_rate": 24000,
        "description": "British female voice — crisp and confident",
    },
    {
        "id": "hi-IN-MadhurNeural",
        "name": "Madhur",
        "language": "Hindi",
        "gender": "Male",
        "locale": "hi-IN",
        "sample_rate": 24000,
        "description": "Hindi male voice — clear and natural",
    },
    {
        "id": "hi-IN-SwaraNeural",
        "name": "Swara",
        "language": "Hindi",
        "gender": "Female",
        "locale": "hi-IN",
        "sample_rate": 24000,
        "description": "Hindi female voice — warm and expressive",
    },
]

# Quick lookup by voice ID
VOICE_MAP: dict[str, dict[str, Any]] = {v["id"]: v for v in SUPPORTED_VOICES}
DEFAULT_VOICE = "en-US-GuyNeural"


# ---------------------------------------------------------------------------
# Result types
# ---------------------------------------------------------------------------


@dataclass
class TTSResult:
    audio_bytes: bytes
    voice: str
    latency_ms: float
    text_length: int
    chunks_used: int = 1


# ---------------------------------------------------------------------------
# TTS Service
# ---------------------------------------------------------------------------


class TTSService:
    """
    Edge TTS synthesis service.

    edge-tts works by streaming audio from Microsoft's servers, so an
    internet connection is required. The library is free with no API key.
    """

    def __init__(
        self,
        default_voice: str = DEFAULT_VOICE,
        rate: str = "+0%",
        pitch: str = "+0Hz",
        chunk_size: int = 200,
    ) -> None:
        self._default_voice = default_voice
        self._rate = rate
        self._pitch = pitch
        self._chunk_size = chunk_size

        log.info(
            "TTSService initialized (default_voice={}, chunk_size={})",
            default_voice,
            chunk_size,
        )

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def synthesize(
        self,
        text: str,
        voice: str | None = None,
        rate: str | None = None,
        pitch: str | None = None,
    ) -> TTSResult:
        """
        Convert text to MP3 speech audio bytes.

        For short texts, synthesizes in one call.
        For longer texts, splits into chunks and concatenates.

        Args:
            text: Plain text to speak. Avoid markdown/symbols.
            voice: Edge TTS voice name. Defaults to service default.
            rate: Speaking rate, e.g. "+10%", "-5%". Defaults to "+0%".
            pitch: Pitch adjustment, e.g. "+5Hz". Defaults to "+0Hz".

        Returns:
            TTSResult with MP3 bytes and metadata.

        Raises:
            RuntimeError: If TTS synthesis fails.
        """
        t0 = time.perf_counter()
        voice = voice or self._default_voice
        rate = rate or self._rate
        pitch = pitch or self._pitch

        if not text or not text.strip():
            raise ValueError("TTS text cannot be empty")

        # Normalize voice name
        voice = self._resolve_voice(voice)

        # Split long text for chunked synthesis
        text_segments = split_text_for_tts(text.strip(), max_chars=self._chunk_size)
        if not text_segments:
            raise ValueError("Text normalization produced empty segments")

        log.debug(
            "TTS: {} chars → {} segments, voice={}",
            len(text),
            len(text_segments),
            voice,
        )

        # Synthesize all segments concurrently (capped at 3 concurrent)
        semaphore = asyncio.Semaphore(3)
        tasks = [
            self._synthesize_segment(seg, voice, rate, pitch, semaphore)
            for seg in text_segments
        ]
        segment_results = await asyncio.gather(*tasks, return_exceptions=True)

        # Collect results, skipping any failed segments
        audio_parts: list[bytes] = []
        for i, result in enumerate(segment_results):
            if isinstance(result, Exception):
                log.warning("TTS segment {} failed: {}", i, result)
            elif result:
                audio_parts.append(result)

        if not audio_parts:
            raise RuntimeError("All TTS segments failed — no audio produced")

        audio_bytes = b"".join(audio_parts)
        latency_ms = (time.perf_counter() - t0) * 1000

        log.info(
            "TTS synthesized {} chars → {} bytes MP3 ({:.0f}ms, {} segments)",
            len(text),
            len(audio_bytes),
            latency_ms,
            len(text_segments),
        )

        return TTSResult(
            audio_bytes=audio_bytes,
            voice=voice,
            latency_ms=latency_ms,
            text_length=len(text),
            chunks_used=len(text_segments),
        )

    async def synthesize_streaming(
        self,
        text: str,
        voice: str | None = None,
        rate: str | None = None,
        pitch: str | None = None,
    ):
        """
        Async generator that yields MP3 audio chunks as they're synthesized.

        Each yielded item is a bytes chunk from the edge-tts stream,
        suitable for base64 encoding and WebSocket transmission.

        Usage:
            async for chunk in tts_service.synthesize_streaming(text):
                await ws.send_json({"type": "audio_chunk", "data": b64(chunk)})
        """
        voice = voice or self._default_voice
        rate = rate or self._rate
        pitch = pitch or self._pitch
        voice = self._resolve_voice(voice)

        communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate, pitch=pitch)

        try:
            async for chunk in communicate.stream():
                if chunk["type"] == "audio" and chunk.get("data"):
                    yield chunk["data"]
        except edge_tts.exceptions.NoAudioReceived:
            log.warning("edge-tts returned no audio for text: {}...", text[:50])
        except Exception as exc:
            log.error("TTS streaming error: {}", exc)
            raise RuntimeError(f"TTS streaming failed: {exc}") from exc

    # ------------------------------------------------------------------
    # Voice management
    # ------------------------------------------------------------------

    def get_voices(self) -> list[VoiceInfo]:
        """Return the list of supported voices as VoiceInfo objects."""
        return [
            VoiceInfo(
                id=v["id"],
                name=v["name"],
                language=v["language"],
                gender=v["gender"],
                locale=v["locale"],
                sample_rate=v.get("sample_rate", 24000),
            )
            for v in SUPPORTED_VOICES
        ]

    def get_voice_info(self, voice_id: str) -> dict[str, Any] | None:
        """Return full voice metadata by ID."""
        return VOICE_MAP.get(voice_id)

    def is_valid_voice(self, voice_id: str) -> bool:
        return voice_id in VOICE_MAP

    def _resolve_voice(self, voice: str) -> str:
        """
        Validate and resolve a voice name.
        Falls back to default if the requested voice is unknown.
        """
        if voice in VOICE_MAP:
            return voice

        # Try case-insensitive match
        lower_map = {k.lower(): k for k in VOICE_MAP}
        if voice.lower() in lower_map:
            return lower_map[voice.lower()]

        log.warning(
            "Unknown voice '{}', falling back to '{}'",
            voice,
            self._default_voice,
        )
        return self._default_voice

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    async def _synthesize_segment(
        self,
        text: str,
        voice: str,
        rate: str,
        pitch: str,
        semaphore: asyncio.Semaphore,
    ) -> bytes:
        """Synthesize a single text segment to MP3 bytes."""
        async with semaphore:
            communicate = edge_tts.Communicate(
                text=text,
                voice=voice,
                rate=rate,
                pitch=pitch,
            )

            buf = io.BytesIO()
            try:
                async for chunk in communicate.stream():
                    if chunk["type"] == "audio" and chunk.get("data"):
                        buf.write(chunk["data"])
            except edge_tts.exceptions.NoAudioReceived:
                log.warning("No audio for segment: '{}'", text[:40])
                return b""
            except Exception as exc:
                raise RuntimeError(f"Segment synthesis failed: {exc}") from exc

            return buf.getvalue()

    async def get_status(self) -> dict[str, Any]:
        """Return service status for health checks."""
        return {
            "ready": True,
            "default_voice": self._default_voice,
            "voice_count": len(SUPPORTED_VOICES),
            "provider": "edge-tts (Microsoft Edge TTS)",
        }

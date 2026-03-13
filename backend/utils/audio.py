"""
Audio utility functions for VoiceForge.

Handles:
- WebM/Opus → WAV conversion via ffmpeg subprocess
- PCM silence detection
- MP3 byte chunking for streaming
- WAV header parsing
"""

import asyncio
import io
import math
import struct
import subprocess
import tempfile
import wave
from pathlib import Path
from typing import Generator

import numpy as np

from utils.logger import get_logger

log = get_logger(__name__)


# ---------------------------------------------------------------------------
# Format conversion
# ---------------------------------------------------------------------------


async def webm_to_wav(
    webm_bytes: bytes,
    sample_rate: int = 16000,
    channels: int = 1,
) -> bytes:
    """
    Convert WebM/Opus audio bytes to WAV using ffmpeg.

    Args:
        webm_bytes: Raw WebM audio data from browser MediaRecorder.
        sample_rate: Target sample rate (16 kHz for Whisper).
        channels: Number of output channels (1 = mono).

    Returns:
        WAV audio bytes.

    Raises:
        RuntimeError: If ffmpeg conversion fails.
    """
    if not webm_bytes:
        raise ValueError("Empty audio data received")

    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel", "error",
        "-i", "pipe:0",          # read from stdin
        "-ar", str(sample_rate),  # resample
        "-ac", str(channels),     # mono
        "-f", "wav",
        "pipe:1",                 # write to stdout
    ]

    try:
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await asyncio.wait_for(
            proc.communicate(input=webm_bytes),
            timeout=30.0,
        )
    except asyncio.TimeoutError:
        proc.kill()
        raise RuntimeError("ffmpeg conversion timed out after 30 seconds")
    except FileNotFoundError:
        raise RuntimeError(
            "ffmpeg not found. Please install ffmpeg: https://ffmpeg.org/download.html"
        )

    if proc.returncode != 0:
        err = stderr.decode("utf-8", errors="replace").strip()
        raise RuntimeError(f"ffmpeg conversion failed (code {proc.returncode}): {err}")

    if not stdout:
        raise RuntimeError("ffmpeg produced empty output")

    log.debug(
        "webm_to_wav: {} bytes → {} bytes WAV ({} Hz, {} ch)",
        len(webm_bytes),
        len(stdout),
        sample_rate,
        channels,
    )
    return stdout


def bytes_to_wav(
    pcm_bytes: bytes,
    sample_rate: int = 16000,
    channels: int = 1,
    sampwidth: int = 2,
) -> bytes:
    """Wrap raw PCM bytes in a proper WAV container."""
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(sampwidth)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm_bytes)
    return buf.getvalue()


# ---------------------------------------------------------------------------
# Silence detection
# ---------------------------------------------------------------------------


def is_silent(wav_bytes: bytes, threshold: float = 0.01) -> bool:
    """
    Detect if a WAV buffer contains mostly silence.

    Uses RMS (root mean square) amplitude. Returns True if the audio
    is below the silence threshold — no point transcribing silence.

    Args:
        wav_bytes: Valid WAV audio bytes.
        threshold: RMS threshold (0.0–1.0). Typical silence < 0.01.

    Returns:
        True if audio is considered silent.
    """
    try:
        buf = io.BytesIO(wav_bytes)
        with wave.open(buf, "rb") as wf:
            sampwidth = wf.getsampwidth()
            nframes = wf.getnframes()

            if nframes == 0:
                return True

            raw = wf.readframes(nframes)

        # Decode to float32 [-1, 1]
        if sampwidth == 2:
            samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
        elif sampwidth == 4:
            samples = np.frombuffer(raw, dtype=np.int32).astype(np.float32) / 2147483648.0
        elif sampwidth == 1:
            samples = (np.frombuffer(raw, dtype=np.uint8).astype(np.float32) - 128.0) / 128.0
        else:
            return False  # Unknown format, assume not silent

        if len(samples) == 0:
            return True

        rms = float(np.sqrt(np.mean(samples**2)))
        log.debug("Silence check: RMS={:.4f}, threshold={:.4f}", rms, threshold)
        return rms < threshold

    except Exception as exc:
        log.warning("Silence detection failed: {}", exc)
        return False  # Fail open — let transcription decide


def get_audio_duration_ms(wav_bytes: bytes) -> float:
    """Return the duration of a WAV file in milliseconds."""
    try:
        buf = io.BytesIO(wav_bytes)
        with wave.open(buf, "rb") as wf:
            frames = wf.getnframes()
            rate = wf.getframerate()
            return (frames / rate) * 1000.0
    except Exception:
        return 0.0


# ---------------------------------------------------------------------------
# MP3 chunking for streaming TTS
# ---------------------------------------------------------------------------


def chunk_mp3_bytes(
    mp3_bytes: bytes,
    chunk_size_bytes: int = 32 * 1024,  # 32 KB
) -> list[bytes]:
    """
    Split MP3 bytes into roughly equal chunks for streaming.

    The browser's Audio API can start playback as soon as the first
    chunk arrives, reducing perceived latency significantly.

    Args:
        mp3_bytes: Complete MP3 audio data.
        chunk_size_bytes: Target size per chunk (default 32 KB).

    Returns:
        List of byte chunks. Always at least one element.
    """
    if not mp3_bytes:
        return []

    if len(mp3_bytes) <= chunk_size_bytes:
        return [mp3_bytes]

    chunks: list[bytes] = []
    offset = 0
    while offset < len(mp3_bytes):
        end = min(offset + chunk_size_bytes, len(mp3_bytes))
        chunks.append(mp3_bytes[offset:end])
        offset = end

    log.debug(
        "chunk_mp3_bytes: {} bytes → {} chunks (~{} B each)",
        len(mp3_bytes),
        len(chunks),
        chunk_size_bytes,
    )
    return chunks


def split_text_for_tts(text: str, max_chars: int = 200) -> list[str]:
    """
    Split a long text string into TTS-friendly segments.

    Respects sentence boundaries where possible to keep prosody natural.
    Falls back to word boundaries if no sentence boundary is found.

    Args:
        text: Input text to split.
        max_chars: Maximum characters per segment.

    Returns:
        List of text segments.
    """
    text = text.strip()
    if not text:
        return []

    if len(text) <= max_chars:
        return [text]

    # Try splitting on sentence boundaries first
    import re
    sentence_endings = re.compile(r"(?<=[.!?])\s+")
    sentences = sentence_endings.split(text)

    segments: list[str] = []
    current = ""

    for sentence in sentences:
        if not sentence:
            continue

        if len(current) + len(sentence) + 1 <= max_chars:
            current = f"{current} {sentence}".strip() if current else sentence
        else:
            if current:
                segments.append(current)
            # If single sentence is too long, split on words
            if len(sentence) > max_chars:
                words = sentence.split()
                word_chunk = ""
                for word in words:
                    if len(word_chunk) + len(word) + 1 <= max_chars:
                        word_chunk = f"{word_chunk} {word}".strip() if word_chunk else word
                    else:
                        if word_chunk:
                            segments.append(word_chunk)
                        word_chunk = word
                if word_chunk:
                    current = word_chunk
                else:
                    current = ""
            else:
                current = sentence

    if current:
        segments.append(current)

    return [s for s in segments if s.strip()]

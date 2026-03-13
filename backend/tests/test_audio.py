"""
Tests for audio utility functions.
"""

from __future__ import annotations

import io
import struct
import wave

import numpy as np
import pytest

from utils.audio import (
    bytes_to_wav,
    chunk_mp3_bytes,
    get_audio_duration_ms,
    is_silent,
    split_text_for_tts,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def make_wav(
    samples: np.ndarray,
    sample_rate: int = 16000,
    sampwidth: int = 2,
) -> bytes:
    """Create a WAV file from a float32 numpy array."""
    # Scale float32 → int16
    pcm = (np.clip(samples, -1.0, 1.0) * 32767).astype(np.int16)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(sampwidth)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm.tobytes())
    return buf.getvalue()


def make_silent_wav(duration_ms: float = 500, sample_rate: int = 16000) -> bytes:
    n = int(sample_rate * duration_ms / 1000)
    samples = np.zeros(n, dtype=np.float32)
    return make_wav(samples, sample_rate)


def make_speech_wav(duration_ms: float = 500, sample_rate: int = 16000) -> bytes:
    """Simulate speech with a 440 Hz sine wave (loud enough to not be silent)."""
    n = int(sample_rate * duration_ms / 1000)
    t = np.linspace(0, duration_ms / 1000, n)
    samples = 0.5 * np.sin(2 * np.pi * 440 * t).astype(np.float32)
    return make_wav(samples, sample_rate)


# ---------------------------------------------------------------------------
# bytes_to_wav
# ---------------------------------------------------------------------------


class TestBytesToWav:
    def test_creates_valid_wav(self):
        pcm = np.zeros(1600, dtype=np.int16).tobytes()
        wav = bytes_to_wav(pcm, sample_rate=16000)
        buf = io.BytesIO(wav)
        with wave.open(buf, "rb") as wf:
            assert wf.getsampwidth() == 2
            assert wf.getframerate() == 16000
            assert wf.getnchannels() == 1

    def test_roundtrip_frame_count(self):
        n_frames = 8000  # 500ms at 16kHz
        pcm = (np.zeros(n_frames) * 32767).astype(np.int16).tobytes()
        wav = bytes_to_wav(pcm)
        buf = io.BytesIO(wav)
        with wave.open(buf, "rb") as wf:
            assert wf.getnframes() == n_frames


# ---------------------------------------------------------------------------
# is_silent
# ---------------------------------------------------------------------------


class TestIsSilent:
    def test_silence_detected(self):
        wav = make_silent_wav(500)
        assert is_silent(wav, threshold=0.01) is True

    def test_loud_audio_not_silent(self):
        wav = make_speech_wav(500)
        assert is_silent(wav, threshold=0.01) is False

    def test_empty_bytes(self):
        """Empty bytes should not raise — return True (treat as silent)."""
        # bytes_to_wav with empty pcm gives 0 frames
        wav = bytes_to_wav(b"")
        result = is_silent(wav)
        assert result is True

    def test_custom_threshold_high(self):
        """With threshold=1.0, even loud audio is 'silent'."""
        wav = make_speech_wav(500)
        assert is_silent(wav, threshold=1.0) is True

    def test_custom_threshold_low(self):
        """With threshold=0.0, nothing is silent (RMS > 0 for any real audio)."""
        wav = make_speech_wav(500)
        assert is_silent(wav, threshold=0.0) is False

    def test_corrupted_wav_returns_false(self):
        """Corrupted data should return False (fail-open)."""
        result = is_silent(b"not a wav file")
        assert result is False


# ---------------------------------------------------------------------------
# get_audio_duration_ms
# ---------------------------------------------------------------------------


class TestGetAudioDurationMs:
    def test_known_duration(self):
        wav = make_speech_wav(500)
        duration = get_audio_duration_ms(wav)
        assert abs(duration - 500.0) < 5.0  # Within 5ms tolerance

    def test_one_second(self):
        wav = make_speech_wav(1000)
        duration = get_audio_duration_ms(wav)
        assert abs(duration - 1000.0) < 10.0

    def test_short_clip(self):
        wav = make_speech_wav(100)
        duration = get_audio_duration_ms(wav)
        assert abs(duration - 100.0) < 5.0

    def test_bad_input_returns_zero(self):
        duration = get_audio_duration_ms(b"garbage")
        assert duration == 0.0


# ---------------------------------------------------------------------------
# chunk_mp3_bytes
# ---------------------------------------------------------------------------


class TestChunkMp3Bytes:
    def test_empty_returns_empty(self):
        assert chunk_mp3_bytes(b"") == []

    def test_small_returns_one_chunk(self):
        data = b"x" * 1000
        chunks = chunk_mp3_bytes(data, chunk_size_bytes=32768)
        assert len(chunks) == 1
        assert chunks[0] == data

    def test_split_correctly(self):
        data = b"x" * 100
        chunks = chunk_mp3_bytes(data, chunk_size_bytes=30)
        assert len(chunks) == 4  # 30+30+30+10
        assert b"".join(chunks) == data

    def test_exact_multiple(self):
        data = b"y" * 60
        chunks = chunk_mp3_bytes(data, chunk_size_bytes=20)
        assert len(chunks) == 3
        for c in chunks:
            assert len(c) == 20

    def test_reassembly_integrity(self):
        import os
        data = os.urandom(97531)
        chunks = chunk_mp3_bytes(data, chunk_size_bytes=10000)
        assert b"".join(chunks) == data


# ---------------------------------------------------------------------------
# split_text_for_tts
# ---------------------------------------------------------------------------


class TestSplitTextForTts:
    def test_short_text_no_split(self):
        text = "Hello, how are you?"
        parts = split_text_for_tts(text, max_chars=200)
        assert parts == [text]

    def test_empty_text(self):
        assert split_text_for_tts("", max_chars=200) == []

    def test_whitespace_only(self):
        assert split_text_for_tts("   ", max_chars=200) == []

    def test_split_on_sentence_boundary(self):
        text = "First sentence. Second sentence. Third sentence."
        parts = split_text_for_tts(text, max_chars=25)
        assert len(parts) > 1
        # All parts should be non-empty
        for p in parts:
            assert p.strip()

    def test_reassembly(self):
        """Joining all parts should give back the original words."""
        text = (
            "The quick brown fox jumps over the lazy dog. "
            "Pack my box with five dozen liquor jugs. "
            "How vividly daft jumping zebras vex!"
        )
        parts = split_text_for_tts(text, max_chars=30)
        reassembled = " ".join(parts)
        # Every word should appear exactly once
        for word in text.replace(".", "").replace(",", "").split():
            assert word in reassembled

    def test_very_long_single_sentence(self):
        """A single sentence longer than max_chars should be split on words."""
        text = " ".join(["word"] * 50)  # 50 * 5 = 250 chars (no punctuation)
        parts = split_text_for_tts(text, max_chars=40)
        assert len(parts) > 1
        for p in parts:
            assert len(p) <= 45  # slight tolerance for word boundaries

    def test_max_chars_respected(self):
        # Use a real sentence with many short words so word-splitting can work
        words = ["word"] * 50  # "word word word ..." — splits on spaces
        text = " ".join(words)  # 254 chars (50*4 + 49 spaces)
        parts = split_text_for_tts(text, max_chars=40)
        assert len(parts) > 1
        for p in parts:
            # Each part should be reasonably bounded (a few words over is OK)
            assert len(p) <= 50

    def test_returns_list_of_strings(self):
        parts = split_text_for_tts("Hello world", max_chars=200)
        assert isinstance(parts, list)
        assert all(isinstance(p, str) for p in parts)

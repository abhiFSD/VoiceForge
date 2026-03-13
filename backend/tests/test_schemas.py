"""
Tests for Pydantic schema validation — WebSocket protocol messages.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from models.schemas import (
    AIResponseMessage,
    AIThinkingMessage,
    AudioChunkMessage,
    AudioChunkServerMessage,
    AudioCompleteMessage,
    AudioFormat,
    ClearHistoryMessage,
    ConfigMessage,
    ConversationMessage,
    ConversationResponse,
    DeleteConversationResponse,
    ErrorMessage,
    HealthResponse,
    MessageRole,
    PingMessage,
    PongMessage,
    SessionState,
    StartRecordingMessage,
    StatusMessage,
    StopRecordingMessage,
    TokenUsage,
    ToolCallResult,
    TranscriptionMessage,
    VoiceInfo,
    VoicesResponse,
)


# ---------------------------------------------------------------------------
# Client → Server messages
# ---------------------------------------------------------------------------


class TestAudioChunkMessage:
    def test_valid(self):
        msg = AudioChunkMessage(data="dGVzdA==", format=AudioFormat.WEBM)
        assert msg.type == "audio_chunk"
        assert msg.data == "dGVzdA=="
        assert msg.format == AudioFormat.WEBM

    def test_default_sequence(self):
        msg = AudioChunkMessage(data="abc")
        assert msg.sequence == 0

    def test_invalid_negative_sequence(self):
        with pytest.raises(ValidationError):
            AudioChunkMessage(data="abc", sequence=-1)

    def test_json_roundtrip(self):
        msg = AudioChunkMessage(data="hello", format="webm", sequence=3)
        serialized = msg.model_dump()
        assert serialized["type"] == "audio_chunk"
        assert serialized["sequence"] == 3

    def test_missing_data(self):
        with pytest.raises(ValidationError):
            AudioChunkMessage()


class TestStartStopRecording:
    def test_start_type(self):
        msg = StartRecordingMessage()
        assert msg.type == "start_recording"

    def test_stop_type(self):
        msg = StopRecordingMessage()
        assert msg.type == "stop_recording"

    def test_start_serialized(self):
        d = StartRecordingMessage().model_dump()
        assert d == {"type": "start_recording"}


class TestConfigMessage:
    def test_all_fields(self):
        msg = ConfigMessage(voice="en-US-AriaNeural", language="en")
        assert msg.voice == "en-US-AriaNeural"
        assert msg.language == "en"

    def test_optional_fields(self):
        msg = ConfigMessage()
        assert msg.voice is None
        assert msg.language is None

    def test_empty_voice_coerced_to_none(self):
        msg = ConfigMessage(voice="   ")
        assert msg.voice is None

    def test_type_literal(self):
        assert ConfigMessage().type == "config"


class TestClearHistoryMessage:
    def test_type(self):
        assert ClearHistoryMessage().type == "clear_history"


class TestPingMessage:
    def test_has_timestamp(self):
        msg = PingMessage()
        assert msg.timestamp > 0

    def test_type(self):
        assert PingMessage().type == "ping"


# ---------------------------------------------------------------------------
# Server → Client messages
# ---------------------------------------------------------------------------


class TestTranscriptionMessage:
    def test_valid(self):
        msg = TranscriptionMessage(
            text="Hello world",
            confidence=0.95,
            language="en",
            latency_ms=230.5,
        )
        assert msg.type == "transcription"
        assert msg.text == "Hello world"

    def test_confidence_bounds(self):
        with pytest.raises(ValidationError):
            TranscriptionMessage(text="x", confidence=1.5, latency_ms=100)
        with pytest.raises(ValidationError):
            TranscriptionMessage(text="x", confidence=-0.1, latency_ms=100)

    def test_negative_latency(self):
        with pytest.raises(ValidationError):
            TranscriptionMessage(text="x", confidence=0.9, latency_ms=-1)

    def test_optional_language(self):
        msg = TranscriptionMessage(text="x", confidence=0.8, latency_ms=50)
        assert msg.language is None


class TestAIResponseMessage:
    def test_basic(self):
        msg = AIResponseMessage(text="The weather is nice.", latency_ms=450)
        assert msg.type == "ai_response"
        assert msg.text == "The weather is nice."
        assert msg.tool_calls == []
        assert msg.token_usage is None

    def test_with_tool_calls(self):
        tc = ToolCallResult(tool_name="get_weather", arguments={"city": "London"}, result="Rainy")
        msg = AIResponseMessage(text="It's rainy.", latency_ms=200, tool_calls=[tc])
        assert len(msg.tool_calls) == 1
        assert msg.tool_calls[0].tool_name == "get_weather"

    def test_with_token_usage(self):
        usage = TokenUsage(prompt_tokens=100, completion_tokens=50, total_tokens=150)
        msg = AIResponseMessage(text="Hi", latency_ms=100, token_usage=usage)
        assert msg.token_usage.total_tokens == 150


class TestAudioChunkServerMessage:
    def test_valid(self):
        msg = AudioChunkServerMessage(
            data="AAAAAAAA",
            chunk_index=0,
            total_chunks=3,
            voice="en-US-GuyNeural",
        )
        assert msg.type == "audio_chunk"
        assert msg.chunk_index == 0
        assert msg.total_chunks == 3

    def test_invalid_total_chunks_zero(self):
        with pytest.raises(ValidationError):
            AudioChunkServerMessage(data="x", chunk_index=0, total_chunks=0)

    def test_negative_chunk_index(self):
        with pytest.raises(ValidationError):
            AudioChunkServerMessage(data="x", chunk_index=-1, total_chunks=1)


class TestAudioCompleteMessage:
    def test_valid(self):
        msg = AudioCompleteMessage(total_latency_ms=1200, total_chunks=3)
        assert msg.type == "audio_complete"
        assert msg.total_latency_ms == 1200

    def test_zero_chunks_allowed(self):
        msg = AudioCompleteMessage(total_latency_ms=0, total_chunks=0)
        assert msg.total_chunks == 0


class TestStatusMessage:
    def test_all_states(self):
        for state in SessionState:
            msg = StatusMessage(state=state)
            assert msg.state == state
            assert msg.type == "status"

    def test_optional_message(self):
        msg = StatusMessage(state=SessionState.READY)
        assert msg.message is None
        msg2 = StatusMessage(state=SessionState.PROCESSING, message="Working...")
        assert msg2.message == "Working..."


class TestErrorMessage:
    def test_basic(self):
        msg = ErrorMessage(message="Something failed")
        assert msg.type == "error"
        assert msg.recoverable is True

    def test_non_recoverable(self):
        msg = ErrorMessage(message="Fatal error", recoverable=False)
        assert msg.recoverable is False

    def test_with_code(self):
        msg = ErrorMessage(message="Not found", code="NOT_FOUND")
        assert msg.code == "NOT_FOUND"


class TestPongMessage:
    def test_has_server_time(self):
        msg = PongMessage()
        assert msg.type == "pong"
        assert "T" in msg.server_time  # ISO 8601 datetime


# ---------------------------------------------------------------------------
# Sub-models
# ---------------------------------------------------------------------------


class TestToolCallResult:
    def test_basic(self):
        tc = ToolCallResult(tool_name="calculate", arguments={"expression": "2+2"}, result="4")
        assert tc.tool_name == "calculate"
        assert tc.result == "4"

    def test_with_error(self):
        tc = ToolCallResult(tool_name="bad_tool", error="Unknown tool")
        assert tc.error == "Unknown tool"
        assert tc.result is None


class TestTokenUsage:
    def test_defaults(self):
        usage = TokenUsage()
        assert usage.prompt_tokens == 0
        assert usage.completion_tokens == 0
        assert usage.total_tokens == 0

    def test_with_values(self):
        usage = TokenUsage(prompt_tokens=50, completion_tokens=25, total_tokens=75)
        assert usage.total_tokens == 75


# ---------------------------------------------------------------------------
# REST schemas
# ---------------------------------------------------------------------------


class TestHealthResponse:
    def test_valid(self):
        resp = HealthResponse(
            status="ok",
            version="1.0.0",
            models={"whisper": "base (loaded)", "llm": "gemini-2.0-flash (ready)"},
            uptime_seconds=3600.5,
        )
        assert resp.status == "ok"
        assert "whisper" in resp.models


class TestVoiceInfo:
    def test_valid(self):
        v = VoiceInfo(
            id="en-US-GuyNeural",
            name="Guy",
            language="English",
            gender="Male",
            locale="en-US",
        )
        assert v.sample_rate == 24000  # default


class TestVoicesResponse:
    def test_with_voices(self):
        v = VoiceInfo(id="en-US-GuyNeural", name="Guy", language="English", gender="Male", locale="en-US")
        resp = VoicesResponse(voices=[v], default_voice="en-US-GuyNeural")
        assert len(resp.voices) == 1
        assert resp.default_voice == "en-US-GuyNeural"


class TestConversationResponse:
    def test_empty_conversation(self):
        resp = ConversationResponse(
            session_id="test-123",
            messages=[],
            message_count=0,
        )
        assert resp.session_id == "test-123"
        assert resp.messages == []

    def test_with_messages(self):
        msg = ConversationMessage(
            role=MessageRole.USER,
            content="Hello",
            timestamp=datetime.now(timezone.utc),
        )
        resp = ConversationResponse(
            session_id="s1",
            messages=[msg],
            message_count=1,
        )
        assert resp.message_count == 1
        assert resp.messages[0].role == MessageRole.USER


class TestDeleteConversationResponse:
    def test_deleted(self):
        resp = DeleteConversationResponse(
            session_id="s1",
            deleted=True,
            message="Conversation history cleared",
        )
        assert resp.deleted is True

    def test_not_found(self):
        resp = DeleteConversationResponse(
            session_id="s1",
            deleted=False,
            message="Session not found",
        )
        assert resp.deleted is False


# ---------------------------------------------------------------------------
# JSON serialization roundtrip
# ---------------------------------------------------------------------------


class TestJsonRoundtrip:
    """Ensure all messages can be serialized to JSON and back."""

    def _roundtrip(self, msg):
        serialized = msg.model_dump()
        json_str = json.dumps(serialized)
        loaded = json.loads(json_str)
        assert loaded["type"] == serialized["type"]
        return loaded

    def test_transcription_roundtrip(self):
        msg = TranscriptionMessage(text="Hi", confidence=0.9, latency_ms=100)
        self._roundtrip(msg)

    def test_audio_complete_roundtrip(self):
        msg = AudioCompleteMessage(total_latency_ms=500, total_chunks=2)
        self._roundtrip(msg)

    def test_status_roundtrip(self):
        msg = StatusMessage(state=SessionState.PROCESSING, message="thinking...")
        data = self._roundtrip(msg)
        assert data["state"] == "processing"

    def test_error_roundtrip(self):
        msg = ErrorMessage(message="Oops", code="ERR_001", recoverable=True)
        data = self._roundtrip(msg)
        assert data["code"] == "ERR_001"

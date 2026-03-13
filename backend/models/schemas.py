"""
Pydantic schemas for VoiceForge WebSocket protocol and REST API.

All WebSocket messages are JSON with a mandatory "type" discriminator field.
"""

from __future__ import annotations

from enum import Enum
from typing import Annotated, Any, Literal, Union
from datetime import datetime, timezone

from pydantic import BaseModel, Field, field_validator


# ---------------------------------------------------------------------------
# Enumerations
# ---------------------------------------------------------------------------


class SessionState(str, Enum):
    READY = "ready"
    LISTENING = "listening"
    PROCESSING = "processing"
    SPEAKING = "speaking"
    ERROR = "error"


class AudioFormat(str, Enum):
    WEBM = "webm"
    WAV = "wav"
    MP3 = "mp3"
    OGG = "ogg"


class MessageRole(str, Enum):
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


# ---------------------------------------------------------------------------
# Client → Server messages
# ---------------------------------------------------------------------------


class AudioChunkMessage(BaseModel):
    """Client sends a base64-encoded audio chunk."""
    type: Literal["audio_chunk"] = "audio_chunk"
    data: str = Field(..., description="Base64-encoded audio bytes")
    format: AudioFormat = AudioFormat.WEBM
    sequence: int = Field(default=0, ge=0, description="Chunk sequence number")


class StartRecordingMessage(BaseModel):
    """Client signals it has begun recording."""
    type: Literal["start_recording"] = "start_recording"


class StopRecordingMessage(BaseModel):
    """Client signals it has finished recording — process buffered audio."""
    type: Literal["stop_recording"] = "stop_recording"


class ConfigMessage(BaseModel):
    """Client updates session configuration."""
    type: Literal["config"] = "config"
    voice: str | None = Field(None, description="TTS voice name, e.g. en-US-GuyNeural")
    language: str | None = Field(None, description="STT language code, e.g. 'en'")
    response_language: str | None = Field(None, description="Language for LLM responses")

    @field_validator("voice")
    @classmethod
    def validate_voice(cls, v: str | None) -> str | None:
        if v is not None and len(v.strip()) == 0:
            return None
        return v


class ClearHistoryMessage(BaseModel):
    """Client requests conversation history to be cleared."""
    type: Literal["clear_history"] = "clear_history"


class PingMessage(BaseModel):
    """Heartbeat ping from client."""
    type: Literal["ping"] = "ping"
    timestamp: float = Field(default_factory=lambda: datetime.now(timezone.utc).timestamp())


# Discriminated union for all client messages
ClientMessage = Annotated[
    Union[
        AudioChunkMessage,
        StartRecordingMessage,
        StopRecordingMessage,
        ConfigMessage,
        ClearHistoryMessage,
        PingMessage,
    ],
    Field(discriminator="type"),
]


# ---------------------------------------------------------------------------
# Server → Client messages
# ---------------------------------------------------------------------------


class TranscriptionMessage(BaseModel):
    """Whisper STT result."""
    type: Literal["transcription"] = "transcription"
    text: str
    confidence: float = Field(ge=0.0, le=1.0, description="Whisper avg log-prob score")
    language: str | None = None
    latency_ms: float = Field(ge=0.0)


class AIThinkingMessage(BaseModel):
    """Streaming partial response from LLM (sent while generating)."""
    type: Literal["ai_thinking"] = "ai_thinking"
    text: str
    chunk_index: int = Field(ge=0)


class AIResponseMessage(BaseModel):
    """Complete LLM response."""
    type: Literal["ai_response"] = "ai_response"
    text: str
    latency_ms: float = Field(ge=0.0)
    tool_calls: list[ToolCallResult] = Field(default_factory=list)
    token_usage: TokenUsage | None = None


class AudioChunkServerMessage(BaseModel):
    """TTS audio chunk for streaming playback."""
    type: Literal["audio_chunk"] = "audio_chunk"
    data: str = Field(..., description="Base64-encoded MP3 bytes")
    chunk_index: int = Field(ge=0)
    total_chunks: int = Field(ge=1)
    voice: str | None = None


class AudioCompleteMessage(BaseModel):
    """Signals TTS streaming is complete."""
    type: Literal["audio_complete"] = "audio_complete"
    total_latency_ms: float = Field(ge=0.0)
    total_chunks: int = Field(ge=0)
    voice: str | None = None


class StatusMessage(BaseModel):
    """Session state update."""
    type: Literal["status"] = "status"
    state: SessionState
    message: str | None = None


class ErrorMessage(BaseModel):
    """Non-fatal error notification."""
    type: Literal["error"] = "error"
    message: str
    code: str | None = None
    recoverable: bool = True


class PongMessage(BaseModel):
    """Heartbeat pong response."""
    type: Literal["pong"] = "pong"
    timestamp: float = Field(default_factory=lambda: datetime.now(timezone.utc).timestamp())
    server_time: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


# ---------------------------------------------------------------------------
# Sub-models
# ---------------------------------------------------------------------------


class ToolCallResult(BaseModel):
    """Result of a Gemini function call."""
    tool_name: str
    arguments: dict[str, Any] = Field(default_factory=dict)
    result: Any = None
    error: str | None = None


class TokenUsage(BaseModel):
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0


# ---------------------------------------------------------------------------
# REST API schemas
# ---------------------------------------------------------------------------


class HealthResponse(BaseModel):
    status: str = "ok"
    version: str
    models: dict[str, str]
    uptime_seconds: float


class VoiceInfo(BaseModel):
    id: str
    name: str
    language: str
    gender: str
    locale: str
    sample_rate: int = 24000


class VoicesResponse(BaseModel):
    voices: list[VoiceInfo]
    default_voice: str


class ConversationMessage(BaseModel):
    role: MessageRole
    content: str
    timestamp: datetime
    metadata: dict[str, Any] = Field(default_factory=dict)


class ConversationResponse(BaseModel):
    session_id: str
    messages: list[ConversationMessage]
    message_count: int
    created_at: datetime | None = None
    last_active: datetime | None = None


class StatsResponse(BaseModel):
    total_sessions: int
    active_sessions: int
    total_messages: int
    total_transcriptions: int
    total_tts_requests: int
    avg_transcription_latency_ms: float
    avg_llm_latency_ms: float
    avg_tts_latency_ms: float
    uptime_seconds: float


class DeleteConversationResponse(BaseModel):
    session_id: str
    deleted: bool
    message: str

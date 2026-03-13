"""
VoiceForge Backend Configuration
Pydantic-settings based config with environment variable support.
"""

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # App
    app_name: str = "VoiceForge API"
    app_version: str = "1.0.0"
    debug: bool = False
    host: str = "0.0.0.0"
    port: int = 8000

    # CORS
    allowed_origins: list[str] = Field(
        default=["http://localhost:3000", "http://localhost:5173", "http://127.0.0.1:3000"]
    )

    # Google Gemini
    gemini_api_key: str = Field(default="", description="Google Gemini API key")
    gemini_model: str = "gemini-2.0-flash"
    gemini_max_tokens: int = 1024
    gemini_temperature: float = 0.7

    # Whisper STT
    whisper_model: Literal["tiny", "base", "small", "medium", "large"] = "base"
    whisper_device: Literal["cpu", "cuda", "auto"] = "auto"
    whisper_language: str | None = None  # None = auto-detect

    # Audio processing
    audio_sample_rate: int = 16000
    audio_silence_threshold: float = 0.01  # RMS threshold for silence detection
    audio_min_duration_ms: int = 300       # Minimum audio duration to transcribe
    audio_max_duration_s: int = 60         # Maximum recording duration

    # TTS
    default_voice: str = "en-US-GuyNeural"
    tts_rate: str = "+0%"
    tts_pitch: str = "+0Hz"
    tts_chunk_size: int = 200  # Characters per TTS chunk

    # Memory
    memory_max_messages: int = 20
    memory_session_ttl_seconds: int = 3600  # 1 hour
    memory_cleanup_interval_seconds: int = 300  # 5 min cleanup cycle

    # WebSocket
    ws_ping_interval: float = 30.0
    ws_ping_timeout: float = 10.0
    ws_max_message_size: int = 10 * 1024 * 1024  # 10MB

    # Logging
    log_level: str = "INFO"
    log_format: str = "json"

    @field_validator("gemini_api_key")
    @classmethod
    def validate_gemini_key(cls, v: str) -> str:
        # Allow empty key for local/dev usage (will fail at runtime, not startup)
        return v.strip()

    @property
    def whisper_device_resolved(self) -> str:
        if self.whisper_device == "auto":
            try:
                import torch
                return "cuda" if torch.cuda.is_available() else "cpu"
            except ImportError:
                return "cpu"
        return self.whisper_device


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings singleton."""
    return Settings()

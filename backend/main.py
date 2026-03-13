"""
VoiceForge Backend — FastAPI application.

Real-time AI voice assistant with:
- WebSocket endpoint for full-duplex voice pipeline
- REST endpoints for health, voices, conversation history, and stats
- Google Gemini Flash LLM with function calling
- Local OpenAI Whisper STT
- Microsoft Edge TTS synthesis
"""

from __future__ import annotations

import asyncio
import base64
import json
import os
import time
import uuid
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from typing import Any

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from config import get_settings
from models.schemas import (
    AIResponseMessage,
    AIThinkingMessage,
    AudioChunkServerMessage,
    AudioCompleteMessage,
    AudioFormat,
    ConversationMessage,
    ConversationResponse,
    DeleteConversationResponse,
    ErrorMessage,
    HealthResponse,
    PongMessage,
    SessionState,
    StatusMessage,
    StatsResponse,
    TranscriptionMessage,
    VoicesResponse,
)
from services.llm_service import LLMService
from services.memory_service import MemoryService
from services.stt_service import STTService
from services.tts_service import TTSService
from utils.audio import chunk_mp3_bytes, webm_to_wav
from utils.logger import get_logger, setup_logging

settings = get_settings()
setup_logging(level=settings.log_level, fmt=settings.log_format)
log = get_logger(__name__)

# ---------------------------------------------------------------------------
# Global service instances
# ---------------------------------------------------------------------------

stt_service: STTService
llm_service: LLMService
tts_service: TTSService
memory_service: MemoryService
startup_time: float = time.monotonic()

# ---------------------------------------------------------------------------
# Stats tracking
# ---------------------------------------------------------------------------


@dataclass
class GlobalStats:
    total_sessions: int = 0
    total_messages: int = 0
    total_transcriptions: int = 0
    total_tts_requests: int = 0
    transcription_latencies: list[float] = field(default_factory=list)
    llm_latencies: list[float] = field(default_factory=list)
    tts_latencies: list[float] = field(default_factory=list)

    def avg(self, lst: list[float]) -> float:
        return sum(lst) / len(lst) if lst else 0.0

    def record_transcription(self, latency_ms: float) -> None:
        self.total_transcriptions += 1
        self.transcription_latencies.append(latency_ms)
        if len(self.transcription_latencies) > 1000:
            self.transcription_latencies = self.transcription_latencies[-500:]

    def record_llm(self, latency_ms: float) -> None:
        self.llm_latencies.append(latency_ms)
        if len(self.llm_latencies) > 1000:
            self.llm_latencies = self.llm_latencies[-500:]

    def record_tts(self, latency_ms: float) -> None:
        self.total_tts_requests += 1
        self.tts_latencies.append(latency_ms)
        if len(self.tts_latencies) > 1000:
            self.tts_latencies = self.tts_latencies[-500:]


stats = GlobalStats()

# ---------------------------------------------------------------------------
# Application lifecycle
# ---------------------------------------------------------------------------


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize and teardown all services."""
    global stt_service, llm_service, tts_service, memory_service

    log.info("Starting VoiceForge backend v{}", settings.app_version)

    # Initialize services
    stt_service = STTService(
        model_name=settings.whisper_model,
        device=settings.whisper_device_resolved,
        language=settings.whisper_language,
        silence_threshold=settings.audio_silence_threshold,
        min_duration_ms=settings.audio_min_duration_ms,
    )

    llm_service = LLMService(
        api_key=settings.gemini_api_key,
        model_name=settings.gemini_model,
        max_output_tokens=settings.gemini_max_tokens,
        temperature=settings.gemini_temperature,
    )

    tts_service = TTSService(
        default_voice=settings.default_voice,
        rate=settings.tts_rate,
        pitch=settings.tts_pitch,
        chunk_size=settings.tts_chunk_size,
    )

    memory_service = MemoryService(
        max_messages=settings.memory_max_messages,
        session_ttl_seconds=settings.memory_session_ttl_seconds,
        cleanup_interval_seconds=settings.memory_cleanup_interval_seconds,
    )

    # Start background services
    await memory_service.start()

    # Pre-load Whisper model in background (non-blocking)
    asyncio.create_task(
        _preload_whisper(),
        name="whisper-preload",
    )

    # Initialize LLM (quick, just SDK setup)
    try:
        llm_service.initialize()
    except Exception as exc:
        log.warning("LLM initialization warning (may need GEMINI_API_KEY): {}", exc)

    log.info("VoiceForge backend started successfully")
    yield

    # Teardown
    log.info("Shutting down VoiceForge backend...")
    await memory_service.stop()
    log.info("Shutdown complete")


async def _preload_whisper() -> None:
    """Pre-load the Whisper model so first request is instant."""
    try:
        await stt_service.load_model()
    except Exception as exc:
        log.warning("Whisper preload failed (will retry on first use): {}", exc)


# ---------------------------------------------------------------------------
# FastAPI app
# ---------------------------------------------------------------------------

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "Real-time AI voice assistant backend. "
        "WebSocket voice pipeline with Whisper STT, Gemini LLM, and Edge TTS."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# WebSocket connection manager
# ---------------------------------------------------------------------------


class ConnectionManager:
    """Manages active WebSocket connections with per-session state."""

    def __init__(self) -> None:
        self._connections: dict[str, WebSocket] = {}
        self._session_voices: dict[str, str] = {}
        self._session_languages: dict[str, str] = {}
        self._audio_buffers: dict[str, list[bytes]] = {}
        self._recording_flags: dict[str, bool] = {}
        self._lock = asyncio.Lock()

    async def connect(self, session_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        async with self._lock:
            self._connections[session_id] = websocket
            self._audio_buffers[session_id] = []
            self._recording_flags[session_id] = False
            self._session_voices[session_id] = settings.default_voice
        stats.total_sessions += 1
        log.info("WebSocket connected: session={}", session_id)

    async def disconnect(self, session_id: str) -> None:
        async with self._lock:
            self._connections.pop(session_id, None)
            self._audio_buffers.pop(session_id, None)
            self._recording_flags.pop(session_id, None)
            self._session_voices.pop(session_id, None)
            self._session_languages.pop(session_id, None)
        log.info("WebSocket disconnected: session={}", session_id)

    async def send_json(self, session_id: str, data: dict[str, Any]) -> bool:
        """Send JSON message to a specific session. Returns False if disconnected."""
        async with self._lock:
            ws = self._connections.get(session_id)
        if ws is None:
            return False
        try:
            await ws.send_json(data)
            return True
        except Exception as exc:
            log.warning("Failed to send to session {}: {}", session_id, exc)
            return False

    def get_voice(self, session_id: str) -> str:
        return self._session_voices.get(session_id, settings.default_voice)

    def get_language(self, session_id: str) -> str | None:
        return self._session_languages.get(session_id)

    def set_config(
        self,
        session_id: str,
        voice: str | None = None,
        language: str | None = None,
    ) -> None:
        if voice:
            self._session_voices[session_id] = voice
        if language:
            self._session_languages[session_id] = language

    def append_audio(self, session_id: str, chunk: bytes) -> None:
        if session_id in self._audio_buffers:
            self._audio_buffers[session_id].append(chunk)

    def get_and_clear_audio(self, session_id: str) -> bytes:
        chunks = self._audio_buffers.get(session_id, [])
        self._audio_buffers[session_id] = []
        return b"".join(chunks)

    def set_recording(self, session_id: str, recording: bool) -> None:
        self._recording_flags[session_id] = recording

    def is_recording(self, session_id: str) -> bool:
        return self._recording_flags.get(session_id, False)

    def is_connected(self, session_id: str) -> bool:
        return session_id in self._connections


manager = ConnectionManager()


# ---------------------------------------------------------------------------
# WebSocket endpoint
# ---------------------------------------------------------------------------


@app.websocket("/ws/voice/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str):
    """
    Main WebSocket voice pipeline endpoint.

    Full-duplex voice communication:
    1. Client sends audio chunks (base64 WebM)
    2. Server transcribes with Whisper
    3. Server queries Gemini for response
    4. Server synthesizes speech with Edge TTS
    5. Server streams audio back in chunks

    Session state is maintained per connection.
    """
    await manager.connect(session_id, websocket)

    # Send initial ready status
    await manager.send_json(
        session_id,
        StatusMessage(state=SessionState.READY, message="Connected and ready").model_dump(),
    )

    try:
        while True:
            # Receive raw message
            try:
                raw = await asyncio.wait_for(
                    websocket.receive_text(),
                    timeout=settings.ws_ping_interval * 2,
                )
            except asyncio.TimeoutError:
                # Send ping to check if client is still alive
                try:
                    await websocket.send_json({"type": "ping"})
                except Exception:
                    break
                continue

            # Parse message
            try:
                msg = json.loads(raw)
            except json.JSONDecodeError as exc:
                await manager.send_json(
                    session_id,
                    ErrorMessage(
                        message=f"Invalid JSON: {exc}",
                        code="PARSE_ERROR",
                    ).model_dump(),
                )
                continue

            msg_type = msg.get("type", "")

            # ----------------------------------------------------------------
            # Dispatch on message type
            # ----------------------------------------------------------------

            if msg_type == "ping":
                await manager.send_json(session_id, PongMessage().model_dump())

            elif msg_type == "start_recording":
                manager.set_recording(session_id, True)
                await manager.send_json(
                    session_id,
                    StatusMessage(state=SessionState.LISTENING).model_dump(),
                )
                log.debug("Session {} started recording", session_id)

            elif msg_type == "stop_recording":
                manager.set_recording(session_id, False)
                await manager.send_json(
                    session_id,
                    StatusMessage(state=SessionState.PROCESSING).model_dump(),
                )

                # Process accumulated audio
                audio_data = manager.get_and_clear_audio(session_id)
                if audio_data:
                    asyncio.create_task(
                        _process_audio_pipeline(session_id, audio_data, "webm"),
                        name=f"pipeline-{session_id}",
                    )
                else:
                    await manager.send_json(
                        session_id,
                        ErrorMessage(
                            message="No audio data received",
                            code="NO_AUDIO",
                        ).model_dump(),
                    )
                    await manager.send_json(
                        session_id,
                        StatusMessage(state=SessionState.READY).model_dump(),
                    )

            elif msg_type == "audio_chunk":
                # Accumulate audio chunks during recording
                audio_b64 = msg.get("data", "")
                if audio_b64:
                    try:
                        chunk_bytes = base64.b64decode(audio_b64)
                        manager.append_audio(session_id, chunk_bytes)
                    except Exception as exc:
                        log.warning("Failed to decode audio chunk: {}", exc)

            elif msg_type == "config":
                voice = msg.get("voice")
                language = msg.get("language")

                # Validate voice
                if voice and not tts_service.is_valid_voice(voice):
                    await manager.send_json(
                        session_id,
                        ErrorMessage(
                            message=f"Unknown voice: {voice}. Use GET /api/voices for available options.",
                            code="INVALID_VOICE",
                        ).model_dump(),
                    )
                    voice = None

                manager.set_config(session_id, voice=voice, language=language)
                await manager.send_json(
                    session_id,
                    StatusMessage(
                        state=SessionState.READY,
                        message=f"Config updated (voice={voice or 'unchanged'}, lang={language or 'unchanged'})",
                    ).model_dump(),
                )
                log.info("Session {} config updated: voice={}, lang={}", session_id, voice, language)

            elif msg_type == "clear_history":
                await memory_service.clear_session(session_id)
                await manager.send_json(
                    session_id,
                    StatusMessage(
                        state=SessionState.READY,
                        message="Conversation history cleared",
                    ).model_dump(),
                )

            else:
                await manager.send_json(
                    session_id,
                    ErrorMessage(
                        message=f"Unknown message type: '{msg_type}'",
                        code="UNKNOWN_TYPE",
                    ).model_dump(),
                )

    except WebSocketDisconnect:
        log.info("WebSocket disconnected: session={}", session_id)
    except Exception as exc:
        log.error("WebSocket error for session {}: {}", session_id, exc)
        try:
            await websocket.send_json(
                ErrorMessage(
                    message="Internal server error",
                    code="INTERNAL_ERROR",
                    recoverable=False,
                ).model_dump()
            )
        except Exception:
            pass
    finally:
        await manager.disconnect(session_id)


# ---------------------------------------------------------------------------
# Audio pipeline (runs as background task per request)
# ---------------------------------------------------------------------------


async def _process_audio_pipeline(
    session_id: str,
    audio_bytes: bytes,
    audio_format: str,
) -> None:
    """
    Full voice pipeline: audio → transcription → LLM → TTS → send back.

    This runs as an asyncio task so the WebSocket can continue receiving
    messages (e.g., another recording) while processing.
    """
    pipeline_start = time.perf_counter()

    async def send(data: dict[str, Any]) -> bool:
        return await manager.send_json(session_id, data)

    # ------------------------------------------------------------------
    # Step 1: Audio conversion (WebM → WAV)
    # ------------------------------------------------------------------
    try:
        wav_bytes = await webm_to_wav(
            audio_bytes,
            sample_rate=settings.audio_sample_rate,
        )
    except RuntimeError as exc:
        log.error("Audio conversion failed: {}", exc)
        await send(
            ErrorMessage(
                message=f"Audio processing failed: {exc}",
                code="AUDIO_CONVERSION_ERROR",
            ).model_dump()
        )
        await send(StatusMessage(state=SessionState.READY).model_dump())
        return

    # ------------------------------------------------------------------
    # Step 2: Whisper transcription
    # ------------------------------------------------------------------
    try:
        language = manager.get_language(session_id)
        stt_result = await stt_service.transcribe(wav_bytes, language=language)
    except Exception as exc:
        log.error("Transcription failed: {}", exc)
        await send(
            ErrorMessage(
                message="Transcription failed. Please try again.",
                code="STT_ERROR",
            ).model_dump()
        )
        await send(StatusMessage(state=SessionState.READY).model_dump())
        return

    stats.record_transcription(stt_result.latency_ms)

    if stt_result.is_empty or not stt_result.text:
        log.info("Empty transcription for session {}, skipping pipeline", session_id)
        await send(
            ErrorMessage(
                message="No speech detected. Please speak clearly and try again.",
                code="EMPTY_TRANSCRIPTION",
            ).model_dump()
        )
        await send(StatusMessage(state=SessionState.READY).model_dump())
        return

    # Send transcription to client
    await send(
        TranscriptionMessage(
            text=stt_result.text,
            confidence=stt_result.confidence,
            language=stt_result.language,
            latency_ms=stt_result.latency_ms,
        ).model_dump()
    )

    # Store user message in memory
    await memory_service.add_message(session_id, "user", stt_result.text)
    stats.total_messages += 1

    # ------------------------------------------------------------------
    # Step 3: LLM response (Gemini Flash)
    # ------------------------------------------------------------------
    history = await memory_service.get_gemini_history(session_id)
    # Remove the last message (just added user message) — history already has it
    # We pass history BEFORE the current message (the model handles it internally)
    history_without_last = history[:-1] if history else []

    llm_result = await llm_service.chat(
        user_message=stt_result.text,
        history=history_without_last,
    )
    stats.record_llm(llm_result.latency_ms)

    if llm_result.error and not llm_result.text:
        await send(
            ErrorMessage(
                message="AI response failed. Please try again.",
                code="LLM_ERROR",
            ).model_dump()
        )
        await send(StatusMessage(state=SessionState.READY).model_dump())
        return

    # Send AI response to client
    await send(
        AIResponseMessage(
            text=llm_result.text,
            latency_ms=llm_result.latency_ms,
            tool_calls=llm_result.tool_calls,
            token_usage=llm_result.token_usage,
        ).model_dump()
    )

    # Store assistant response in memory
    await memory_service.add_message(session_id, "assistant", llm_result.text)
    stats.total_messages += 1

    # ------------------------------------------------------------------
    # Step 4: Text-to-Speech synthesis
    # ------------------------------------------------------------------
    await send(StatusMessage(state=SessionState.SPEAKING).model_dump())

    voice = manager.get_voice(session_id)

    try:
        tts_result = await tts_service.synthesize(text=llm_result.text, voice=voice)
    except Exception as exc:
        log.error("TTS synthesis failed: {}", exc)
        await send(
            ErrorMessage(
                message="Speech synthesis failed. Response text was sent.",
                code="TTS_ERROR",
            ).model_dump()
        )
        await send(StatusMessage(state=SessionState.READY).model_dump())
        return

    stats.record_tts(tts_result.latency_ms)

    # ------------------------------------------------------------------
    # Step 5: Stream audio chunks back to client
    # ------------------------------------------------------------------
    audio_chunks = chunk_mp3_bytes(tts_result.audio_bytes, chunk_size_bytes=32 * 1024)
    total_chunks = len(audio_chunks)

    for i, chunk in enumerate(audio_chunks):
        success = await send(
            AudioChunkServerMessage(
                data=base64.b64encode(chunk).decode("utf-8"),
                chunk_index=i,
                total_chunks=total_chunks,
                voice=voice,
            ).model_dump()
        )
        if not success:
            log.warning("Client disconnected mid-stream at chunk {}/{}", i, total_chunks)
            return

        # Small yield to avoid blocking the event loop on large audio
        if i % 5 == 0:
            await asyncio.sleep(0)

    total_latency_ms = (time.perf_counter() - pipeline_start) * 1000

    await send(
        AudioCompleteMessage(
            total_latency_ms=total_latency_ms,
            total_chunks=total_chunks,
            voice=voice,
        ).model_dump()
    )

    await send(StatusMessage(state=SessionState.READY).model_dump())

    log.info(
        "Pipeline complete: session={}, transcription='{:.40s}', total_latency={:.0f}ms",
        session_id,
        stt_result.text,
        total_latency_ms,
    )


# ---------------------------------------------------------------------------
# REST endpoints
# ---------------------------------------------------------------------------


@app.get("/health", response_model=HealthResponse, tags=["System"])
async def health_check() -> HealthResponse:
    """
    Health check endpoint.

    Returns service status and model availability.
    Useful for load balancer health probes and monitoring.
    """
    uptime = time.monotonic() - startup_time

    stt_status = await stt_service.get_status()
    llm_status = await llm_service.get_status()
    tts_status = await tts_service.get_status()

    return HealthResponse(
        status="ok",
        version=settings.app_version,
        models={
            "whisper": f"{stt_status['model']} ({'loaded' if stt_status['loaded'] else 'not loaded'})",
            "llm": f"{llm_status['model']} ({'ready' if llm_status['initialized'] else 'not ready'})",
            "tts": f"edge-tts ({'ready' if tts_status['ready'] else 'unavailable'})",
        },
        uptime_seconds=round(uptime, 2),
    )


@app.get("/api/voices", response_model=VoicesResponse, tags=["TTS"])
async def list_voices() -> VoicesResponse:
    """
    List all available TTS voices.

    Returns voice metadata including name, language, gender, and locale.
    Use the voice `id` when sending a `config` WebSocket message.
    """
    voices = tts_service.get_voices()
    return VoicesResponse(
        voices=voices,
        default_voice=settings.default_voice,
    )


@app.get(
    "/api/conversation/{session_id}",
    response_model=ConversationResponse,
    tags=["Conversation"],
)
async def get_conversation(session_id: str) -> ConversationResponse:
    """
    Retrieve conversation history for a session.

    Returns the sliding window of recent messages (up to max_messages).
    """
    messages = await memory_service.get_history(session_id)
    info = await memory_service.get_session_info(session_id)

    if info is None and not messages:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Session '{session_id}' not found",
        )

    return ConversationResponse(
        session_id=session_id,
        messages=messages,
        message_count=len(messages),
        created_at=info["created_at"] if info else None,
        last_active=info["last_active"] if info else None,
    )


@app.delete(
    "/api/conversation/{session_id}",
    response_model=DeleteConversationResponse,
    tags=["Conversation"],
)
async def delete_conversation(session_id: str) -> DeleteConversationResponse:
    """
    Clear the conversation history for a session.

    This removes all messages but keeps the session alive.
    The same session_id can continue to be used.
    """
    deleted = await memory_service.clear_session(session_id)
    return DeleteConversationResponse(
        session_id=session_id,
        deleted=deleted,
        message=(
            "Conversation history cleared"
            if deleted
            else f"Session '{session_id}' not found"
        ),
    )


@app.get("/api/stats", response_model=StatsResponse, tags=["System"])
async def get_stats() -> StatsResponse:
    """
    Get aggregate usage statistics.

    Includes session counts, message throughput, and average latencies
    for each pipeline stage (STT, LLM, TTS).
    """
    uptime = time.monotonic() - startup_time
    mem_stats = await memory_service.get_stats()

    return StatsResponse(
        total_sessions=stats.total_sessions,
        active_sessions=mem_stats["active_sessions"],
        total_messages=stats.total_messages,
        total_transcriptions=stats.total_transcriptions,
        total_tts_requests=stats.total_tts_requests,
        avg_transcription_latency_ms=round(stats.avg(stats.transcription_latencies), 1),
        avg_llm_latency_ms=round(stats.avg(stats.llm_latencies), 1),
        avg_tts_latency_ms=round(stats.avg(stats.tts_latencies), 1),
        uptime_seconds=round(uptime, 2),
    )


# ---------------------------------------------------------------------------
# Error handlers
# ---------------------------------------------------------------------------


@app.exception_handler(404)
async def not_found_handler(request, exc):
    return JSONResponse(
        status_code=404,
        content={"error": "Not Found", "detail": str(exc.detail)},
    )


@app.exception_handler(500)
async def internal_error_handler(request, exc):
    log.error("Unhandled exception: {}", exc)
    return JSONResponse(
        status_code=500,
        content={"error": "Internal Server Error", "detail": "An unexpected error occurred"},
    )


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_config=None,  # We use loguru
        ws_ping_interval=settings.ws_ping_interval,
        ws_ping_timeout=settings.ws_ping_timeout,
    )

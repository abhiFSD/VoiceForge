"""
Conversation Memory Service for VoiceForge.

Provides session-based sliding-window conversation history with:
- Automatic expiry after TTL (default 1 hour)
- Sliding window keeping last N messages
- Summary generation for long sessions
- Thread-safe in-memory storage
"""

from __future__ import annotations

import asyncio
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

from models.schemas import ConversationMessage, MessageRole
from utils.logger import get_logger

log = get_logger(__name__)


class SessionData:
    """Internal state for a single conversation session."""

    __slots__ = ("session_id", "messages", "created_at", "last_active", "summary")

    def __init__(self, session_id: str) -> None:
        self.session_id = session_id
        self.messages: list[ConversationMessage] = []
        self.created_at: datetime = datetime.now(timezone.utc)
        self.last_active: datetime = datetime.now(timezone.utc)
        self.summary: str | None = None

    def touch(self) -> None:
        self.last_active = datetime.now(timezone.utc)

    def age_seconds(self) -> float:
        now = datetime.now(timezone.utc)
        return (now - self.last_active).total_seconds()


class MemoryService:
    """
    Session-based conversation memory with sliding window and auto-cleanup.

    Usage:
        memory = MemoryService(max_messages=20, session_ttl_seconds=3600)
        await memory.start()  # starts background cleanup task

        memory.add_message(session_id, "user", "Hello!")
        history = memory.get_history(session_id)
        formatted = memory.get_gemini_history(session_id)
    """

    def __init__(
        self,
        max_messages: int = 20,
        session_ttl_seconds: int = 3600,
        cleanup_interval_seconds: int = 300,
    ) -> None:
        self._max_messages = max_messages
        self._ttl_seconds = session_ttl_seconds
        self._cleanup_interval = cleanup_interval_seconds
        self._sessions: dict[str, SessionData] = {}
        self._lock = asyncio.Lock()
        self._cleanup_task: asyncio.Task | None = None

        # Global counters
        self._total_sessions_created: int = 0
        self._total_messages_stored: int = 0

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    async def start(self) -> None:
        """Start the background cleanup coroutine."""
        if self._cleanup_task is None or self._cleanup_task.done():
            self._cleanup_task = asyncio.create_task(
                self._cleanup_loop(), name="memory-cleanup"
            )
            log.info(
                "MemoryService started (max_msgs={}, ttl={}s)",
                self._max_messages,
                self._ttl_seconds,
            )

    async def stop(self) -> None:
        """Stop the background cleanup coroutine."""
        if self._cleanup_task and not self._cleanup_task.done():
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass
        log.info("MemoryService stopped")

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def add_message(
        self,
        session_id: str,
        role: str | MessageRole,
        content: str,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        """
        Add a message to the session history.

        Automatically applies the sliding window — oldest messages are
        dropped when the limit is exceeded.
        """
        async with self._lock:
            session = self._get_or_create_session(session_id)
            session.touch()

            msg = ConversationMessage(
                role=MessageRole(role),
                content=content,
                timestamp=datetime.now(timezone.utc),
                metadata=metadata or {},
            )
            session.messages.append(msg)
            self._total_messages_stored += 1

            # Apply sliding window
            if len(session.messages) > self._max_messages:
                overflow = len(session.messages) - self._max_messages
                dropped = session.messages[:overflow]
                session.messages = session.messages[overflow:]
                log.debug(
                    "Session {}: dropped {} old messages (window={})",
                    session_id,
                    overflow,
                    self._max_messages,
                )

    async def get_history(self, session_id: str) -> list[ConversationMessage]:
        """Return the full message history for a session."""
        async with self._lock:
            session = self._sessions.get(session_id)
            if session is None:
                return []
            session.touch()
            return list(session.messages)

    async def get_gemini_history(
        self, session_id: str
    ) -> list[dict[str, Any]]:
        """
        Return history formatted for the Gemini SDK's `history` parameter.

        Format: [{"role": "user"|"model", "parts": [{"text": "..."}]}, ...]
        """
        async with self._lock:
            session = self._sessions.get(session_id)
            if session is None:
                return []
            session.touch()

            formatted: list[dict[str, Any]] = []
            for msg in session.messages:
                # Gemini uses "model" for assistant, "user" for user
                gemini_role = (
                    "model" if msg.role == MessageRole.ASSISTANT else "user"
                )
                formatted.append(
                    {"role": gemini_role, "parts": [{"text": msg.content}]}
                )
            return formatted

    async def clear_session(self, session_id: str) -> bool:
        """
        Clear all messages for a session.

        Returns True if session existed and was cleared.
        """
        async with self._lock:
            if session_id in self._sessions:
                self._sessions[session_id].messages.clear()
                self._sessions[session_id].summary = None
                self._sessions[session_id].touch()
                log.info("Session {} cleared", session_id)
                return True
            return False

    async def delete_session(self, session_id: str) -> bool:
        """
        Fully remove a session from memory.

        Returns True if session existed.
        """
        async with self._lock:
            if session_id in self._sessions:
                del self._sessions[session_id]
                log.info("Session {} deleted", session_id)
                return True
            return False

    async def session_exists(self, session_id: str) -> bool:
        async with self._lock:
            return session_id in self._sessions

    async def get_session_info(
        self, session_id: str
    ) -> dict[str, Any] | None:
        """Return metadata about a session without the message content."""
        async with self._lock:
            session = self._sessions.get(session_id)
            if session is None:
                return None
            return {
                "session_id": session.session_id,
                "message_count": len(session.messages),
                "created_at": session.created_at,
                "last_active": session.last_active,
                "has_summary": session.summary is not None,
                "age_seconds": session.age_seconds(),
            }

    async def get_all_sessions(self) -> list[dict[str, Any]]:
        """Return metadata for all active sessions."""
        async with self._lock:
            return [
                {
                    "session_id": s.session_id,
                    "message_count": len(s.messages),
                    "created_at": s.created_at,
                    "last_active": s.last_active,
                    "age_seconds": s.age_seconds(),
                }
                for s in self._sessions.values()
            ]

    async def get_stats(self) -> dict[str, Any]:
        """Return aggregate memory statistics."""
        async with self._lock:
            active = len(self._sessions)
            total_msgs = sum(len(s.messages) for s in self._sessions.values())
            return {
                "active_sessions": active,
                "total_sessions_created": self._total_sessions_created,
                "total_messages_in_memory": total_msgs,
                "total_messages_stored_ever": self._total_messages_stored,
                "max_messages_per_session": self._max_messages,
                "session_ttl_seconds": self._ttl_seconds,
            }

    async def generate_summary(self, session_id: str) -> str | None:
        """
        Generate a brief summary of the conversation so far.

        This is a lightweight local summary (no LLM call) that captures
        the main topics discussed. Used when approaching window limits.
        """
        async with self._lock:
            session = self._sessions.get(session_id)
            if session is None or not session.messages:
                return None

            # Count exchanges
            user_msgs = [m for m in session.messages if m.role == MessageRole.USER]
            asst_msgs = [m for m in session.messages if m.role == MessageRole.ASSISTANT]

            # Build a lightweight summary string
            topics: list[str] = []
            for msg in user_msgs[:5]:  # Summarize first 5 user messages
                words = msg.content.split()[:8]
                topics.append(" ".join(words))

            summary = (
                f"Conversation with {len(user_msgs)} user messages "
                f"and {len(asst_msgs)} responses. "
                f"Topics: {'; '.join(topics[:3])}..."
                if topics
                else f"Conversation with {len(session.messages)} messages."
            )

            session.summary = summary
            return summary

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _get_or_create_session(self, session_id: str) -> SessionData:
        """Return existing session or create a new one (must hold lock)."""
        if session_id not in self._sessions:
            self._sessions[session_id] = SessionData(session_id)
            self._total_sessions_created += 1
            log.info("New session created: {}", session_id)
        return self._sessions[session_id]

    async def _cleanup_loop(self) -> None:
        """Background task: expire stale sessions periodically."""
        while True:
            try:
                await asyncio.sleep(self._cleanup_interval)
                await self._cleanup_expired_sessions()
            except asyncio.CancelledError:
                break
            except Exception as exc:
                log.error("Cleanup loop error: {}", exc)

    async def _cleanup_expired_sessions(self) -> None:
        """Remove sessions that have been idle past the TTL."""
        async with self._lock:
            expired = [
                sid
                for sid, session in self._sessions.items()
                if session.age_seconds() > self._ttl_seconds
            ]
            for sid in expired:
                del self._sessions[sid]
                log.info("Session {} expired and removed", sid)

            if expired:
                log.info("Cleanup removed {} expired sessions", len(expired))

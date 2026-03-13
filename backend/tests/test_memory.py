"""
Tests for MemoryService — session memory, sliding window, and cleanup.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone

import pytest
import pytest_asyncio

from services.memory_service import MemoryService
from models.schemas import MessageRole


@pytest_asyncio.fixture
async def memory():
    """Fresh MemoryService for each test."""
    svc = MemoryService(
        max_messages=5,
        session_ttl_seconds=10,
        cleanup_interval_seconds=999,  # Don't run cleanup during tests
    )
    await svc.start()
    yield svc
    await svc.stop()


class TestSessionCreation:
    async def test_add_creates_session(self, memory: MemoryService):
        await memory.add_message("sess1", "user", "Hello")
        assert await memory.session_exists("sess1")

    async def test_new_session_empty(self, memory: MemoryService):
        history = await memory.get_history("nonexistent")
        assert history == []

    async def test_session_exists_false_for_new(self, memory: MemoryService):
        assert not await memory.session_exists("does-not-exist")


class TestMessageStorage:
    async def test_add_and_retrieve_message(self, memory: MemoryService):
        await memory.add_message("sess1", "user", "What's the weather?")
        history = await memory.get_history("sess1")
        assert len(history) == 1
        assert history[0].content == "What's the weather?"
        assert history[0].role == MessageRole.USER

    async def test_multiple_messages(self, memory: MemoryService):
        await memory.add_message("sess1", "user", "Hello")
        await memory.add_message("sess1", "assistant", "Hi there!")
        await memory.add_message("sess1", "user", "How are you?")
        history = await memory.get_history("sess1")
        assert len(history) == 3
        assert history[0].role == MessageRole.USER
        assert history[1].role == MessageRole.ASSISTANT
        assert history[2].role == MessageRole.USER

    async def test_message_has_timestamp(self, memory: MemoryService):
        before = datetime.now(timezone.utc)
        await memory.add_message("sess1", "user", "test")
        after = datetime.now(timezone.utc)
        history = await memory.get_history("sess1")
        ts = history[0].timestamp
        assert before <= ts <= after

    async def test_metadata_stored(self, memory: MemoryService):
        await memory.add_message("sess1", "user", "test", metadata={"latency_ms": 150})
        history = await memory.get_history("sess1")
        assert history[0].metadata["latency_ms"] == 150


class TestSlidingWindow:
    async def test_sliding_window_drops_oldest(self, memory: MemoryService):
        """With max_messages=5, adding 7 should keep only last 5."""
        for i in range(7):
            await memory.add_message("sess1", "user", f"message {i}")

        history = await memory.get_history("sess1")
        assert len(history) == 5
        # Last 5 messages: indices 2..6
        assert history[0].content == "message 2"
        assert history[-1].content == "message 6"

    async def test_exactly_at_limit(self, memory: MemoryService):
        for i in range(5):
            await memory.add_message("sess1", "user", f"msg {i}")
        history = await memory.get_history("sess1")
        assert len(history) == 5

    async def test_one_over_limit(self, memory: MemoryService):
        for i in range(6):
            await memory.add_message("sess1", "user", f"msg {i}")
        history = await memory.get_history("sess1")
        assert len(history) == 5
        assert history[0].content == "msg 1"


class TestGeminiHistory:
    async def test_gemini_format(self, memory: MemoryService):
        await memory.add_message("sess1", "user", "Hello")
        await memory.add_message("sess1", "assistant", "Hi!")
        gemini = await memory.get_gemini_history("sess1")
        assert len(gemini) == 2
        assert gemini[0] == {"role": "user", "parts": [{"text": "Hello"}]}
        assert gemini[1] == {"role": "model", "parts": [{"text": "Hi!"}]}

    async def test_empty_session_gemini(self, memory: MemoryService):
        gemini = await memory.get_gemini_history("nonexistent")
        assert gemini == []

    async def test_system_role_mapped_as_user(self, memory: MemoryService):
        await memory.add_message("sess1", "system", "Be brief.")
        gemini = await memory.get_gemini_history("sess1")
        assert gemini[0]["role"] == "user"


class TestClearAndDelete:
    async def test_clear_session(self, memory: MemoryService):
        await memory.add_message("sess1", "user", "Hello")
        await memory.add_message("sess1", "assistant", "Hi")
        assert await memory.clear_session("sess1") is True
        history = await memory.get_history("sess1")
        assert history == []

    async def test_clear_nonexistent(self, memory: MemoryService):
        assert await memory.clear_session("none") is False

    async def test_delete_session(self, memory: MemoryService):
        await memory.add_message("sess1", "user", "test")
        assert await memory.delete_session("sess1") is True
        assert not await memory.session_exists("sess1")

    async def test_delete_nonexistent(self, memory: MemoryService):
        assert await memory.delete_session("none") is False


class TestExpiry:
    async def test_cleanup_removes_expired_sessions(self):
        """Sessions older than TTL should be removed on cleanup."""
        svc = MemoryService(
            max_messages=10,
            session_ttl_seconds=0,  # Expire immediately
            cleanup_interval_seconds=999,
        )
        await svc.start()

        await svc.add_message("old_sess", "user", "Hello")

        # Force cleanup
        await asyncio.sleep(0.01)  # Let last_active be slightly in the past
        await svc._cleanup_expired_sessions()

        assert not await svc.session_exists("old_sess")
        await svc.stop()


class TestStats:
    async def test_stats_increments(self, memory: MemoryService):
        stats = await memory.get_stats()
        initial = stats["total_sessions_created"]

        await memory.add_message("new_sess", "user", "test")
        stats = await memory.get_stats()
        assert stats["total_sessions_created"] == initial + 1

    async def test_stats_active_sessions(self, memory: MemoryService):
        await memory.add_message("s1", "user", "a")
        await memory.add_message("s2", "user", "b")
        stats = await memory.get_stats()
        assert stats["active_sessions"] == 2


class TestConcurrency:
    async def test_concurrent_writes_same_session(self, memory: MemoryService):
        """Multiple concurrent writes should not corrupt message order."""
        tasks = [
            memory.add_message("shared", "user", f"msg {i}")
            for i in range(20)
        ]
        await asyncio.gather(*tasks)
        history = await memory.get_history("shared")
        # With max_messages=5, exactly 5 messages retained
        assert len(history) == 5

    async def test_concurrent_writes_different_sessions(self, memory: MemoryService):
        tasks = [
            memory.add_message(f"sess_{i}", "user", f"hello from {i}")
            for i in range(10)
        ]
        await asyncio.gather(*tasks)
        stats = await memory.get_stats()
        assert stats["active_sessions"] == 10


class TestSummary:
    async def test_generate_summary(self, memory: MemoryService):
        await memory.add_message("sess1", "user", "What is the weather like today?")
        await memory.add_message("sess1", "assistant", "It's sunny and warm.")
        await memory.add_message("sess1", "user", "What about tomorrow?")
        summary = await memory.generate_summary("sess1")
        assert summary is not None
        assert len(summary) > 10

    async def test_summary_empty_session(self, memory: MemoryService):
        summary = await memory.generate_summary("empty")
        assert summary is None

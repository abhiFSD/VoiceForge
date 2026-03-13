"""
Pytest configuration for VoiceForge backend tests.
"""

import sys
from pathlib import Path

import pytest

# Ensure the backend root is on the Python path so imports work
backend_root = Path(__file__).parent.parent
if str(backend_root) not in sys.path:
    sys.path.insert(0, str(backend_root))


def pytest_configure(config):
    """Register async mode for pytest-asyncio."""
    config.addinivalue_line(
        "markers", "asyncio: mark test as async"
    )

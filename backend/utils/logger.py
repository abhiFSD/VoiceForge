"""
Structured logging with loguru.
Supports JSON output for production and pretty output for development.
"""

import sys
from typing import Any

from loguru import logger


def setup_logging(level: str = "INFO", fmt: str = "json") -> None:
    """Configure loguru with the desired format and level."""
    logger.remove()

    if fmt == "json":
        log_format = (
            '{{"time":"{time:YYYY-MM-DDTHH:mm:ss.SSSZ}",'
            '"level":"{level}",'
            '"name":"{name}",'
            '"function":"{function}",'
            '"line":{line},'
            '"message":"{message}"'
            "}}"
        )
    else:
        log_format = (
            "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
            "<level>{level: <8}</level> | "
            "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> — "
            "<level>{message}</level>"
        )

    logger.add(
        sys.stdout,
        level=level.upper(),
        format=log_format,
        colorize=(fmt != "json"),
        backtrace=True,
        diagnose=True,
    )

    # File sink for errors
    logger.add(
        "logs/errors.log",
        level="ERROR",
        rotation="10 MB",
        retention="7 days",
        compression="gz",
        serialize=(fmt == "json"),
        backtrace=True,
        diagnose=True,
    )


def get_logger(name: str) -> Any:
    """Return a loguru logger bound with the given name."""
    return logger.bind(name=name)


# Default export
__all__ = ["logger", "setup_logging", "get_logger"]

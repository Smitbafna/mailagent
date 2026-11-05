"""Structured logging initialization for mailagent."""

from __future__ import annotations

import logging
import sys

from mailagent.core.errors import MailagentError


def init_logging(level: str = "INFO") -> None:
    """Initialize structured logging for the mailagent application.

    Args:
        level: Log level string (e.g., "DEBUG", "INFO", "WARNING", "ERROR").
    """
    numeric_level = getattr(logging, level.upper(), None)
    if not isinstance(numeric_level, int):
        msg = f"Invalid log level: {level}"
        raise MailagentError(msg)

    # Configure the root logger for the mailagent package
    logging.basicConfig(
        level=numeric_level,
        format="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
        stream=sys.stderr,
    )

    # Ensure the mailagent logger uses the same configuration
    mailagent_logger = logging.getLogger("mailagent")
    mailagent_logger.setLevel(numeric_level)

    # Prevent propagation to root to avoid duplicate logging
    mailagent_logger.propagate = True


def get_logger(name: str = "mailagent") -> logging.Logger:
    """Get a logger instance for the mailagent application.

    Args:
        name: Logger name, typically the module name.

    Returns:
        A configured logging.Logger instance.
    """
    return logging.getLogger(name)


__all__ = ["get_logger", "init_logging"]

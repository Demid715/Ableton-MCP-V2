"""Tests for shared logger module."""

import logging
import sys

from src.shared.logger import get_logger


def test_logger_returns_logger_instance():
    """get_logger returns a logging.Logger."""
    logger = get_logger("test_module")
    assert isinstance(logger, logging.Logger)
    assert logger.name == "test_module"


def test_logger_writes_to_stderr(capsys):
    """Logger outputs to stderr, NOT stdout."""
    logger = get_logger("test_stderr_check")
    logger.info("test message stderr")

    captured = capsys.readouterr()
    assert captured.out == "", "Logger must NOT write to stdout (breaks MCP stdio)"


def test_logger_has_stderr_handler():
    """Logger handler targets stderr."""
    logger = get_logger("test_handler_target")
    assert len(logger.handlers) >= 1

    stderr_handlers = [h for h in logger.handlers if isinstance(h, logging.StreamHandler) and h.stream is sys.stderr]
    assert len(stderr_handlers) >= 1, "Logger must have at least one stderr handler"


def test_logger_no_propagation():
    """Logger does not propagate to root (prevents double logging)."""
    logger = get_logger("test_no_propagate")
    assert logger.propagate is False


def test_logger_reuse():
    """Calling get_logger twice with same name returns same logger, no duplicate handlers."""
    logger1 = get_logger("test_reuse")
    handler_count = len(logger1.handlers)
    logger2 = get_logger("test_reuse")
    assert logger1 is logger2
    assert len(logger2.handlers) == handler_count, "Should not add duplicate handlers"


def test_logger_custom_level():
    """get_logger respects custom log level."""
    logger = get_logger("test_level", level=logging.DEBUG)
    assert logger.level == logging.DEBUG

"""Structured logging to stderr for MCP stdio compatibility."""

import logging
import sys


def get_logger(name: str, level: int = logging.INFO) -> logging.Logger:
    """Create a logger that writes ONLY to stderr.

    MCP servers communicate via stdio (stdin/stdout). Any output to stdout
    would corrupt the JSON-RPC protocol. This logger ensures all log messages
    go to stderr only.

    Args:
        name: Logger name (typically module __name__).
        level: Logging level (default INFO).

    Returns:
        Configured logger instance.
    """
    logger = logging.getLogger(name)

    if logger.handlers:
        return logger

    logger.setLevel(level)

    handler = logging.StreamHandler(sys.stderr)
    handler.setLevel(level)

    formatter = logging.Formatter(
        fmt="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
        datefmt="%H:%M:%S",
    )
    handler.setFormatter(formatter)

    logger.addHandler(handler)
    logger.propagate = False

    return logger

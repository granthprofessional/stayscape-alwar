"""
core/logging_config.py — Central logging setup (Step 2).

Called once at startup from create_app(). All app loggers write through the
same console handler with timestamps so errors are easy to find in the
terminal while running uvicorn.
"""

import logging
import sys


def setup_logging(level: int = logging.INFO) -> None:
    """Configure root/app loggers with a single readable format."""
    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # Console handler → terminal (uvicorn output)
    handler = logging.StreamHandler(stream=sys.stdout)
    handler.setFormatter(formatter)

    root = logging.getLogger()
    root.setLevel(level)

    # Avoid duplicate handlers when --reload restarts the process
    if not any(isinstance(h, logging.StreamHandler) for h in root.handlers):
        root.addHandler(handler)

    # Quieter third-party loggers
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)

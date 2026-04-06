"""
Structured JSON logging configuration.

Instead of plain text log lines like:
    INFO: 2026-04-06 12:30:00 - User logged in

Structured logging outputs JSON like:
    {"timestamp": "2026-04-06T12:30:00Z", "level": "INFO", "message": "User logged in", "user": "admin"}

Why JSON?
    → machines can parse it automatically
    → log aggregation tools (ELK, Datadog, CloudWatch) can search and filter by any field
    → each log entry carries structured context, not just a string

The flow:
    Step 1 → create a JSON formatter that outputs log entries as JSON objects
    Step 2 → attach it to Python's built-in logging system
    Step 3 → every part of the app that calls logging.info() or logging.error()
             now outputs structured JSON
"""

import logging
import sys

from pythonjsonlogger import jsonlogger


def setup_logging(log_level: str = "INFO") -> logging.Logger:
    """
    Configuring the root logger to output structured JSON.

    The flow:
        Step 1 → create a JSON formatter with the fields we want in every log entry
        Step 2 → create a handler that writes to stdout (so Docker can capture it)
        Step 3 → attach the formatter to the handler
        Step 4 → attach the handler to the root logger
        Step 5 → return the logger
    """
    # creating the JSON formatter
    # these fields appear in every log entry automatically
    formatter = jsonlogger.JsonFormatter(
        fmt="%(asctime)s %(name)s %(levelname)s %(message)s",
        rename_fields={
            "asctime": "timestamp",
            "name": "logger",
            "levelname": "level",
        },
        datefmt="%Y-%m-%dT%H:%M:%S",
    )

    # creating a handler that writes to stdout
    # stdout is important for Docker — container logs are captured from stdout
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)

    # configuring the root logger
    logger = logging.getLogger("nhs_gateway")
    logger.setLevel(getattr(logging, log_level.upper(), logging.INFO))
    logger.addHandler(handler)

    # preventing duplicate logs if setup_logging is called more than once
    logger.propagate = False

    return logger


# creating a ready-to-use logger instance
# any file can do: from app.logging_config import logger
logger = setup_logging()

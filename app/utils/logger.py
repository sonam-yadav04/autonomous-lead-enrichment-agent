"""Logging setup for the Autonomous Lead Enrichment Agent."""

import logging

from app.config import LOG_LEVEL

_LOG_FORMAT = "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

_LEVEL = getattr(logging, LOG_LEVEL.upper(), logging.INFO)

logging.basicConfig(
    level=_LEVEL,
    format=_LOG_FORMAT,
    datefmt=_DATE_FORMAT,
)


def get_logger(name: str) -> logging.Logger:
   
    logger = logging.getLogger(name)
    logger.setLevel(_LEVEL)
    return logger

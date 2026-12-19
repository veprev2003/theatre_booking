"""Журнал ошибок приложения: logs/errors.log (дата, время, текст ошибки и трассировка)."""
import logging
import os
from logging.handlers import RotatingFileHandler

from config import ROOT


def get_error_logger():
    logger = logging.getLogger("theatre_errors")
    if not logger.handlers:
        os.makedirs(os.path.join(ROOT, "logs"), exist_ok=True)
        handler = RotatingFileHandler(os.path.join(ROOT, "logs", "errors.log"),
                                      maxBytes=1_000_000, backupCount=3, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        logger.setLevel(logging.INFO)
        logger.addHandler(handler)
    return logger

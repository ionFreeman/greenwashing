"""Logging configuration for SEC EDGAR ingestion pipeline.

Configures dual-destination logging:
- Console Handler: Streamlined INFO-level output for tracking batch progress.
- File Handler: Rotating DEBUG-level log capturing detailed filesystem and
  network I/O.
"""

import logging
import logging.config
from pathlib import Path


def setup_logging(
    log_dir: str | Path = "logs",
    log_file: str = "edgar_ingestion.log",
    default_level: int = logging.DEBUG,
) -> None:
    """Initializes the logging system with console and rotating file handlers.

    Args:
        log_dir: Directory where log files are stored. Defaults to 'logs'.
        log_file: Primary log filename. Defaults to 'edgar_ingestion.log'.
        default_level: Baseline logger logging level. Defaults to DEBUG.
    """
    log_path = Path(log_dir)
    log_path.mkdir(parents=True, exist_ok=True)
    target_file = log_path / log_file

    config = {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {
            "console_format": {
                "format": "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
                "datefmt": "%H:%M:%S",
            },
            "detailed_format": {
                "format": (
                    "%(asctime)s [%(levelname)s] %(name)s "
                    "(%(filename)s:%(lineno)d): %(message)s"
                ),
                "datefmt": "%Y-%m-%d %H:%M:%S",
            },
        },
        "handlers": {
            "console": {
                "class": "logging.StreamHandler",
                "level": "INFO",
                "formatter": "console_format",
                "stream": "ext://sys.stdout",
            },
            "file": {
                "class": "logging.handlers.RotatingFileHandler",
                "level": "DEBUG",
                "formatter": "detailed_format",
                "filename": str(target_file),
                "maxBytes": 10 * 1024 * 1024,  # 10 MB per file
                "backupCount": 5,
                "encoding": "utf-8",
            },
        },
        "root": {
            "level": default_level,
            "handlers": ["console", "file"],
        },
    }
    logging.config.dictConfig(config)
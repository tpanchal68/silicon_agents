# src/utils.py
import os
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path


def setup_logger(name: str, log_file: str = "silicon_agents.log", level=logging.INFO) -> logging.Logger:
    """
    Sets up a standardized, thread-safe logger instance for the application components.
    Configures dual outputs: clear console formatting and a rolling file archive
    stored securely inside the project's data directory.
    """
    logger = logging.getLogger(name)

    # If the logger has already been initialized in this runtime instance, return it to avoid duplicate handlers
    if logger.hasHandlers():
        return logger

    logger.setLevel(level)

    # Define a clean, professional logging format
    log_format = logging.Formatter(
        fmt="[%(asctime)s] [%(levelname)s] [%(name)s] [%(filename)s:%(lineno)d]: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    # 1. Stream Handler (Console Output)
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(log_format)
    logger.addHandler(console_handler)

    # 2. Rotating File Handler (Local Secure File Audit Logging)
    try:
        # Dynamically resolve logs folder inside the project layout to enforce boundaries
        base_dir = Path(__file__).resolve().parent.parent
        logs_dir = base_dir / "src" / "data" / "logs"
        logs_dir.mkdir(parents=True, exist_ok=True)

        full_log_path = logs_dir / log_file

        # Limit log files to 5MB each, keeping up to 3 historic rotations on disk
        file_handler = RotatingFileHandler(
            filename=full_log_path,
            maxBytes=5 * 1024 * 1024,
            backupCount=3,
            encoding="utf-8"
        )
        file_handler.setFormatter(log_format)
        logger.addHandler(file_handler)

    except Exception as e:
        # Fallback safeguard: If permission boundaries block file creation, notify the console stream
        logger.warning(f"File logging could not be initialized at {full_log_path}: {str(e)}")

    return logger

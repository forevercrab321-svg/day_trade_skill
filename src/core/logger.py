from __future__ import annotations

import logging
from pathlib import Path

from rich.logging import RichHandler


def setup_logger(log_dir: str | Path = "logs", name: str = "day_trade_skill") -> logging.Logger:
    Path(log_dir).mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger
    logger.setLevel(logging.INFO)
    formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")

    file_handler = logging.FileHandler(Path(log_dir) / "day_trade_skill.log")
    file_handler.setFormatter(formatter)

    rich_handler = RichHandler(rich_tracebacks=True)
    rich_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(rich_handler)
    return logger

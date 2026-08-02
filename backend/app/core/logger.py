
import sys
from pathlib import Path
from loguru import logger
from app.core.config import settings


def setup_logger():
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)

    logger.remove()

    logger.add(
        sys.stdout,
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: &lt;8} | {module}:{function}:{line} - {message}",
        level=settings.LOG_LEVEL,
    )

    logger.add(
        log_dir / "app.log",
        rotation="10 MB",
        retention="7 days",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: &lt;8} | {module}:{function}:{line} - {message}",
        level=settings.LOG_LEVEL,
        encoding="utf-8",
    )

    return logger


app_logger = setup_logger()


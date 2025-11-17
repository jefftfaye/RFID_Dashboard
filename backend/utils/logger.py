"""
Logging configuration using loguru
"""
import sys
from pathlib import Path
from loguru import logger
from config.settings import settings

# Remove default logger
logger.remove()

# Add console logger
logger.add(
    sys.stdout,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
    level=settings.log_level,
    colorize=True
)

# Add file logger
Path(settings.log_file).parent.mkdir(parents=True, exist_ok=True)
logger.add(
    settings.log_file,
    format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
    level=settings.log_level,
    rotation="10 MB",
    retention="30 days",
    compression="zip"
)

# Export logger
__all__ = ["logger"]

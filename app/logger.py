"""
Модуль для настройки логирования приложения.
"""

import logging
import sys
from typing import Optional

from app.config import settings


def setup_logger(name: str = "prostor-pricing", level: Optional[str] = None) -> logging.Logger:
    """
    Настраивает и возвращает логгер для приложения.
    
    Args:
        name: Имя логгера
        level: Уровень логирования (если не указан, берется из настроек)
    
    Returns:
        Настроенный логгер
    """
    logger = logging.getLogger(name)
    
    # Устанавливаем уровень логирования
    log_level = level or settings.LOG_LEVEL
    logger.setLevel(getattr(logging, log_level.upper()))
    
    # Если обработчики уже добавлены, не добавляем повторно
    if logger.handlers:
        return logger
    
    # Создаем форматтер
    formatter = logging.Formatter(settings.LOG_FORMAT)
    
    # Обработчик для консоли
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # Обработчик для файла (в продакшене)
    if not settings.DEBUG:
        file_handler = logging.FileHandler("app.log")
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    return logger


# Создаем основной логгер приложения
logger = setup_logger()


def get_logger(name: str) -> logging.Logger:
    """
    Возвращает логгер с указанным именем.
    
    Args:
        name: Имя логгера
    
    Returns:
        Логгер
    """
    return logging.getLogger(name)

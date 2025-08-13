"""
Модуль для расчета цен.
Использует ООП подход с сервисами для лучшей архитектуры.
"""

from sqlalchemy.orm import Session

from app.services.pricing_service import calculate_price

# Экспортируем функцию для обратной совместимости
__all__ = ['calculate_price']
"""
Утилиты для приложения.
"""

import hashlib
import json
from typing import Any, Dict, Optional
from datetime import datetime, timezone
from decimal import Decimal


def generate_cache_key(*args: Any) -> str:
    """
    Генерирует ключ кэша из аргументов.
    
    Args:
        *args: Аргументы для генерации ключа
    
    Returns:
        Строка ключа кэша
    """
    key_string = ":".join(str(arg) for arg in args)
    return hashlib.md5(key_string.encode()).hexdigest()


def format_decimal(value: Decimal, places: int = 2) -> str:
    """
    Форматирует Decimal значение.
    
    Args:
        value: Decimal значение
        places: Количество знаков после запятой
    
    Returns:
        Отформатированная строка
    """
    return f"{value:.{places}f}"


def safe_json_dumps(obj: Any) -> str:
    """
    Безопасная сериализация объекта в JSON.
    
    Args:
        obj: Объект для сериализации
    
    Returns:
        JSON строка
    """
    class DecimalEncoder(json.JSONEncoder):
        def default(self, obj):
            if isinstance(obj, Decimal):
                return float(obj)
            if isinstance(obj, datetime):
                return obj.isoformat()
            return super().default(obj)
    
    return json.dumps(obj, cls=DecimalEncoder)


def validate_selector(selector: Dict[str, Any]) -> bool:
    """
    Валидирует селектор акции.
    
    Args:
        selector: Словарь селектора
    
    Returns:
        True если селектор валиден
    """
    if not isinstance(selector, dict):
        return False
    
    # Проверяем, что все ключи - строки
    for key in selector.keys():
        if not isinstance(key, str):
            return False
    
    # Проверяем min_qty
    if "min_qty" in selector:
        try:
            min_qty = int(selector["min_qty"])
            if min_qty < 1:
                return False
        except (ValueError, TypeError):
            return False
    
    # Проверяем store_id
    if "store_id" in selector:
        try:
            store_id = int(selector["store_id"])
            if store_id < 1:
                return False
        except (ValueError, TypeError):
            return False
    
    return True


def calculate_percentage(base: Decimal, percentage: Decimal) -> Decimal:
    """
    Вычисляет процент от базового значения.
    
    Args:
        base: Базовое значение
        percentage: Процент
    
    Returns:
        Результат вычисления
    """
    return (base * percentage / Decimal("100")).quantize(Decimal("0.01"))


def is_valid_sku(sku: str) -> bool:
    """
    Проверяет валидность SKU.
    
    Args:
        sku: SKU для проверки
    
    Returns:
        True если SKU валиден
    """
    if not sku or not isinstance(sku, str):
        return False
    
    # Убираем пробелы
    sku = sku.strip()
    
    # Проверяем длину
    if len(sku) == 0 or len(sku) > 64:
        return False
    
    # Проверяем, что содержит только допустимые символы
    allowed_chars = set("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_.")
    return all(char in allowed_chars for char in sku)


def is_valid_store_code(code: str) -> bool:
    """
    Проверяет валидность кода магазина.
    
    Args:
        code: Код магазина для проверки
    
    Returns:
        True если код валиден
    """
    if not code or not isinstance(code, str):
        return False
    
    # Убираем пробелы
    code = code.strip()
    
    # Проверяем длину
    if len(code) == 0 or len(code) > 32:
        return False
    
    # Проверяем, что содержит только допустимые символы
    allowed_chars = set("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_")
    return all(char in allowed_chars for char in code)


def get_current_timestamp() -> datetime:
    """
    Возвращает текущее время в UTC.
    
    Returns:
        Текущее время в UTC
    """
    return datetime.now(timezone.utc)


def format_timestamp(dt: datetime) -> str:
    """
    Форматирует timestamp в ISO формат.
    
    Args:
        dt: datetime объект
    
    Returns:
        Отформатированная строка
    """
    return dt.isoformat()


def parse_timestamp(timestamp_str: str) -> Optional[datetime]:
    """
    Парсит timestamp из строки.
    
    Args:
        timestamp_str: Строка с timestamp
    
    Returns:
        datetime объект или None
    """
    try:
        return datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
    except (ValueError, TypeError):
        return None

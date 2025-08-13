"""
Кастомные исключения для приложения.
"""

from fastapi import HTTPException, status


class PricingServiceException(Exception):
    """Базовое исключение для сервиса ценообразования."""
    pass


class ProductNotFoundException(PricingServiceException):
    """Исключение, когда товар не найден."""
    
    def __init__(self, sku: str):
        self.sku = sku
        super().__init__(f"Product with SKU '{sku}' not found or inactive")


class StoreNotFoundException(PricingServiceException):
    """Исключение, когда магазин не найден."""
    
    def __init__(self, store_code: str):
        self.store_code = store_code
        super().__init__(f"Store with code '{store_code}' not found")


class PromotionConflictException(PricingServiceException):
    """Исключение при конфликте акций."""
    
    def __init__(self, priority: int, conflicting_promos: list):
        self.priority = priority
        self.conflicting_promos = conflicting_promos
        super().__init__(f"Conflicting promotions with priority {priority}")


class InvalidQuantityException(PricingServiceException):
    """Исключение при невалидном количестве."""
    
    def __init__(self, qty: int):
        self.qty = qty
        super().__init__(f"Invalid quantity: {qty}. Must be greater than 0")


class CacheException(PricingServiceException):
    """Исключение при работе с кэшем."""
    
    def __init__(self, message: str):
        super().__init__(f"Cache error: {message}")


def handle_pricing_exception(exc: PricingServiceException) -> HTTPException:
    """Преобразует кастомные исключения в HTTP исключения."""
    
    if isinstance(exc, ProductNotFoundException):
        return HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc)
        )
    elif isinstance(exc, StoreNotFoundException):
        return HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc)
        )
    elif isinstance(exc, PromotionConflictException):
        return HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc)
        )
    elif isinstance(exc, InvalidQuantityException):
        return HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc)
        )
    elif isinstance(exc, CacheException):
        return HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc)
        )
    else:
        return HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )

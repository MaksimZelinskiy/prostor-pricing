from fastapi import APIRouter, Depends, Response, HTTPException, status
from sqlalchemy.orm import Session
from typing import Dict, Any
import time

from app.database.setup import SessionLocal
from app.schemas import PriceCalcRequest, PriceCalcResponse
from app.clients.pricing import calculate_price
from app.cache import get_client, cache_key
from app.logger import get_logger
from app.config import settings

router = APIRouter()
logger = get_logger(__name__)


def get_db():
    """Dependency для получения сессии базы данных."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/calculate-price", response_model=PriceCalcResponse)
async def post_calculate_price(
    payload: PriceCalcRequest, 
    response: Response, 
    db: Session = Depends(get_db)
) -> PriceCalcResponse:
    """
    Рассчитывает цену товара с учетом акций.
    
    Args:
        payload: Данные для расчета цены
        response: HTTP ответ
        db: Сессия базы данных
    
    Returns:
        Результат расчета цены
    """
    start_time = time.time()
    
    try:
        # Проверяем кэш
        r = get_client()
        key = cache_key(payload.product_sku, payload.store_code, payload.qty)
        if r.get(key):
            response.headers["X-Cache"] = "HIT"
            logger.info(f"Cache hit for key: {key}")
        else:
            response.headers["X-Cache"] = "MISS"
            logger.info(f"Cache miss for key: {key}")
        
        result = calculate_price(db, payload.product_sku, payload.store_code, payload.qty)
        
        # Логируем успешный расчет
        process_time = time.time() - start_time
        logger.info(
            f"Price calculated successfully",
            extra={
                "product_sku": payload.product_sku,
                "store_code": payload.store_code,
                "qty": payload.qty,
                "final_price": result.final_price,
                "process_time": round(process_time, 4),
            }
        )
        
        return result
        
    except Exception as e:
        logger.error(
            f"Error calculating price",
            extra={
                "product_sku": payload.product_sku,
                "store_code": payload.store_code,
                "qty": payload.qty,
                "error": str(e),
            }
        )
        raise


@router.post("/refresh-cache")
async def refresh_cache(
    sku: str | None = None, 
    store: str | None = None, 
    qty: int | None = None
) -> Dict[str, Any]:
    """
    Очищает кэш для указанных параметров.
    
    Args:
        sku: SKU товара
        store: Код магазина
        qty: Количество
    
    Returns:
        Результат очистки кэша
    """
    try:
        r = get_client()
        pattern = "price:*"
        
        if sku and store and qty:
            pattern = cache_key(sku, store, qty)
        elif sku and store:
            pattern = f"price:{sku}:{store}:*"
        elif sku:
            pattern = f"price:{sku}:*"
        
        cnt = 0
        for k in r.scan_iter(pattern):
            r.delete(k)
            cnt += 1
        
        logger.info(f"Cache cleared: {cnt} keys deleted for pattern: {pattern}")
        
        return {"deleted": cnt, "pattern": pattern}
        
    except Exception as e:
        logger.error(f"Error clearing cache: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to clear cache"
        )


@router.get("/health")
async def health_check() -> Dict[str, Any]:
    """
    Проверка здоровья сервиса.
    
    Returns:
        Статус здоровья сервиса
    """
    health_status = {
        "status": "healthy",
        "timestamp": time.time(),
        "version": settings.VERSION,
        "app_name": settings.APP_NAME,
    }
    
    # Проверяем подключение к Redis
    try:
        r = get_client()
        r.ping()
        health_status["redis"] = "connected"
    except Exception as e:
        health_status["redis"] = "disconnected"
        health_status["status"] = "unhealthy"
        logger.error(f"Redis health check failed: {str(e)}")
    
    # Проверяем подключение к базе данных
    try:
        db = SessionLocal()
        from sqlalchemy import text
        db.execute(text("SELECT 1"))
        db.close()
        health_status["database"] = "connected"
    except Exception as e:
        health_status["database"] = "disconnected"
        health_status["status"] = "unhealthy"
        logger.error(f"Database health check failed: {str(e)}")
    
    return health_status


@router.get("/metrics")
async def get_metrics() -> Dict[str, Any]:
    """
    Возвращает метрики сервиса.
    
    Returns:
        Метрики сервиса
    """
    try:
        r = get_client()
        
        # Получаем статистику Redis
        redis_info = r.info()
        
        metrics = {
            "timestamp": time.time(),
            "redis": {
                "connected_clients": redis_info.get("connected_clients", 0),
                "used_memory_human": redis_info.get("used_memory_human", "0B"),
                "total_commands_processed": redis_info.get("total_commands_processed", 0),
            },
            "cache": {
                "total_keys": len(list(r.scan_iter("price:*"))),
            }
        }
        
        return metrics
        
    except Exception as e:
        logger.error(f"Error getting metrics: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get metrics"
        )


@router.get("/")
async def root() -> Dict[str, Any]:
    """
    Корневой endpoint с информацией о сервисе.
    
    Returns:
        Информация о сервисе
    """
    return {
        "app_name": settings.APP_NAME,
        "version": settings.VERSION,
        "description": "Pricing service with promotions and caching",
        "endpoints": {
            "calculate_price": "/calculate-price",
            "refresh_cache": "/refresh-cache",
            "health": "/health",
            "metrics": "/metrics",
            "docs": "/docs",
        }
    }
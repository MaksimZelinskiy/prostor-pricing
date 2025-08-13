"""
Middleware для обработки запросов, ошибок и логирования.
"""

import time
import traceback
from typing import Callable
from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from app.logger import get_logger
from app.config import settings


logger = get_logger(__name__)


class LoggingMiddleware(BaseHTTPMiddleware):
    """Middleware для логирования запросов и ответов."""
    
    def __init__(self, app: ASGIApp):
        super().__init__(app)
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        start_time = time.time()
        
        # Логируем входящий запрос
        logger.info(
            f"Request started: {request.method} {request.url.path}",
            extra={
                "method": request.method,
                "path": request.url.path,
                "query_params": str(request.query_params),
                "client_ip": request.client.host if request.client else None,
                "user_agent": request.headers.get("user-agent"),
            }
        )
        
        try:
            response = await call_next(request)
            
            # Логируем успешный ответ
            process_time = time.time() - start_time
            logger.info(
                f"Request completed: {request.method} {request.url.path} - {response.status_code}",
                extra={
                    "method": request.method,
                    "path": request.url.path,
                    "status_code": response.status_code,
                    "process_time": round(process_time, 4),
                }
            )
            
            # Добавляем время обработки в заголовки
            response.headers["X-Process-Time"] = str(process_time)
            
            return response
            
        except Exception as e:
            # Логируем ошибку
            process_time = time.time() - start_time
            logger.error(
                f"Request failed: {request.method} {request.url.path}",
                extra={
                    "method": request.method,
                    "path": request.url.path,
                    "error": str(e),
                    "traceback": traceback.format_exc(),
                    "process_time": round(process_time, 4),
                }
            )
            raise


class ErrorHandlingMiddleware(BaseHTTPMiddleware):
    """Middleware для обработки ошибок."""
    
    def __init__(self, app: ASGIApp):
        super().__init__(app)
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        try:
            return await call_next(request)
        except Exception as e:
            # Логируем необработанную ошибку
            logger.error(
                f"Unhandled exception: {str(e)}",
                extra={
                    "method": request.method,
                    "path": request.url.path,
                    "error": str(e),
                    "traceback": traceback.format_exc(),
                }
            )
            
            # Возвращаем стандартную ошибку
            return JSONResponse(
                status_code=500,
                content={
                    "error": "Internal server error",
                    "message": "An unexpected error occurred",
                    "request_id": getattr(request.state, "request_id", "unknown"),
                }
            )


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Middleware для ограничения скорости запросов."""
    
    def __init__(self, app: ASGIApp):
        super().__init__(app)
        self.rate_limit = settings.RATE_LIMIT_PER_MINUTE
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Простая реализация rate limiting по IP
        client_ip = request.client.host if request.client else "unknown"
        
        # В реальном приложении здесь была бы проверка через Redis
        # Пока что просто логируем
        logger.debug(f"Rate limit check for IP: {client_ip}")
        
        return await call_next(request)


class RequestIDMiddleware(BaseHTTPMiddleware):
    """Middleware для добавления уникального ID запроса."""
    
    def __init__(self, app: ASGIApp):
        super().__init__(app)
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        import uuid
        
        # Генерируем уникальный ID запроса
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id
        
        response = await call_next(request)
        
        # Добавляем ID запроса в заголовки
        response.headers["X-Request-ID"] = request_id
        
        return response

import json
from typing import Optional
from redis import Redis
from app.config import settings

_redis: Optional[Redis] = None

def get_client() -> Redis:
    global _redis
    if _redis is None:
        _redis = Redis.from_url(settings.REDIS_URL, decode_responses=True)
    return _redis

def cache_key(sku: str, store: str, qty: int) -> str:
    return f"price:{sku}:{store}:{qty}"
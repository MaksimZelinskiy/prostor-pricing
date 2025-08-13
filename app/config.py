from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # Основные настройки
    APP_NAME: str = "prostor-pricing"
    DEBUG: bool = True
    VERSION: str = "1.0.0"
    
    # База данных
    DATABASE_URL: str = "postgresql+psycopg2://postgres:postgres@db:5432/prostor"
    
    # Redis
    REDIS_URL: str = "redis://redis:6379/0"
    CACHE_TTL_SECONDS: int = 60
    
    # Логирование
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    # API настройки
    API_PREFIX: str = "/api/v1"
    RATE_LIMIT_PER_MINUTE: int = 100
    
    # Безопасность
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
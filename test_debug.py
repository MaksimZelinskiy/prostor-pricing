#!/usr/bin/env python3

import os
import sys
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# Устанавливаем переменную окружения для тестов
os.environ['TESTING'] = 'true'

# Добавляем путь к модулям
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.main import app
from app.database.models import Base, Product, Store, Promotion, PromotionRule
from datetime import datetime, timedelta

def test_simple():
    """Простой тест для проверки работы"""
    print("Starting simple test...")
    
    # Создаем in-memory SQLite базу
    SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"
    
    engine = create_engine(
        SQLALCHEMY_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    
    # Создаем таблицы
    Base.metadata.create_all(bind=engine)
    
    # Создаем тестовые данные
    db = TestingSessionLocal()
    try:
        store = Store(code="K01", name="Kyiv One")
        db.add(store)
        
        product = Product(sku="ABC-123", name="Shampoo", base_price=100.00, is_active=True)
        db.add(product)
        
        db.commit()
        
        # Проверяем, что данные созданы
        products = db.query(Product).all()
        stores = db.query(Store).all()
        
        print(f"Products: {len(products)}")
        print(f"Stores: {len(stores)}")
        
        assert len(products) == 1
        assert len(stores) == 1
        
        print("✅ Database test passed!")
        
    finally:
        db.close()

if __name__ == "__main__":
    test_simple()

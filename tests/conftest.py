import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from datetime import datetime, timedelta

# Устанавливаем переменную окружения для тестов
os.environ['TESTING'] = 'true'

from app.main import app
from app.cache import get_client
from app.routers import get_db
from app.database.models import Base, Product, Store, Promotion, PromotionRule

# Создаем in-memory SQLite базу для тестов
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Создаем таблицы в тестовой базе
Base.metadata.create_all(bind=engine)

def override_get_db():
    """Переопределяем получение сессии БД для тестов"""
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

def create_test_data(db):
    """Создает тестовые данные в базе"""
    # Создаем магазин
    store = Store(code="K01", name="Kyiv One")
    db.add(store)
    db.flush()  # Получаем ID
    
    # Создаем продукты
    p1 = Product(sku="ABC-123", name="Shampoo", base_price=100.00, is_active=True)
    p2 = Product(sku="XYZ-999", name="Soap", base_price=50.00, is_active=True)
    db.add_all([p1, p2])
    db.flush()
    
    # Создаем акции
    now = datetime.utcnow()
    promo1 = Promotion(
        name="PROMO-10%",
        starts_at=now - timedelta(days=1),
        ends_at=now + timedelta(days=30),
        is_active=True,
        priority=100,
    )
    promo1.rules = [
        PromotionRule(type="percent", value=10.00, selector={"sku": "ABC-123"})
    ]

    promo2 = Promotion(
        name="PROMO-2x",
        starts_at=now - timedelta(days=1),
        ends_at=now + timedelta(days=30),
        is_active=True,
        priority=50,
    )
    promo2.rules = [
        PromotionRule(type="bundle", value=5.00, selector={"sku": "ABC-123", "min_qty": 2, "mode": "fixed"})
    ]
    db.add_all([promo1, promo2])
    db.commit()

# Для тестов подменим Redis на fakeredis
@pytest.fixture(autouse=True)
def _patch_redis(monkeypatch):
    import fakeredis
    r = fakeredis.FakeRedis(decode_responses=True)
    monkeypatch.setattr("app.cache._redis", r, raising=False)
    yield

@pytest.fixture(autouse=True)
def _clean_database():
    """Очищаем базу данных перед каждым тестом"""
    db = TestingSessionLocal()
    try:
        # Удаляем все данные из таблиц
        for table in reversed(Base.metadata.sorted_tables):
            db.execute(table.delete())
        db.commit()
    finally:
        db.close()
    yield

@pytest.fixture
def client():
    """Создаем тестовый клиент с подмененной базой данных"""
    # Подменяем get_db в приложении
    app.dependency_overrides[get_db] = override_get_db
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()

@pytest.fixture
def db_session():
    """Фикстура для работы с сессией БД в тестах"""
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

@pytest.fixture
def test_data(db_session):
    """Фикстура для создания тестовых данных"""
    create_test_data(db_session)
    return db_session
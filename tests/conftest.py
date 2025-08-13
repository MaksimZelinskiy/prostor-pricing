import os
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.cache import get_client

# Для тестов подменим Redis на fakeredis
@pytest.fixture(autouse=True)
def _patch_redis(monkeypatch):
    import fakeredis
    r = fakeredis.FakeRedis(decode_responses=True)
    monkeypatch.setattr("app.cache._redis", r, raising=False)
    yield

@pytest.fixture
def client():
    return TestClient(app)
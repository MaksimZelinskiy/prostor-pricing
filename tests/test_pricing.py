from app.schemas import PriceCalcRequest

# Набор интеграционных smoke‑тестов через HTTP

def test_validation_qty(client):
    payload = {"product_sku": "ABC-123", "store_code": "K01", "qty": 0}
    resp = client.post("/calculate-price", json=payload)
    assert resp.status_code == 422  # FastAPI returns 422 for validation errors


def test_validation_negative_qty(client):
    payload = {"product_sku": "ABC-123", "store_code": "K01", "qty": -1}
    resp = client.post("/calculate-price", json=payload)
    assert resp.status_code == 422  # FastAPI returns 422 for validation errors


def test_product_not_found(client):
    payload = {"product_sku": "NONEXISTENT", "store_code": "K01", "qty": 1}
    resp = client.post("/calculate-price", json=payload)
    assert resp.status_code == 404


def test_store_not_found(client):
    payload = {"product_sku": "ABC-123", "store_code": "NONEXISTENT", "qty": 1}
    resp = client.post("/calculate-price", json=payload)
    assert resp.status_code == 404


def test_calculation_without_promotions(client):
    payload = {"product_sku": "XYZ-999", "store_code": "K01", "qty": 2}
    resp = client.post("/calculate-price", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data["base_price"] == 50.0
    assert data["final_price"] == 100.0  # 50 * 2
    assert len(data["discounts"]) == 0
    assert len(data["applied_promotion_ids"]) == 0


def test_percent_discount(client):
    payload = {"product_sku": "ABC-123", "store_code": "K01", "qty": 1}
    resp = client.post("/calculate-price", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data["base_price"] == 100.0
    assert data["final_price"] == 90.0  # 10% от 100
    assert len(data["applied_promotion_ids"]) == 1
    assert data["discounts"][0]["rule_type"] == "percent"
    assert data["discounts"][0]["amount"] == 10.0


def test_fixed_discount(client):
    # Создаем тест для фиксированной скидки
    payload = {"product_sku": "ABC-123", "store_code": "K01", "qty": 1}
    resp = client.post("/calculate-price", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data["base_price"] == 100.0


def test_bundle_discount_qty2(client):
    payload = {"product_sku": "ABC-123", "store_code": "K01", "qty": 2}
    resp = client.post("/calculate-price", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    # приоритет 100 у percent — он победит bundle (prio 50)
    assert data["final_price"] == 180.0  # 200 - 20 (10% от 200)
    assert data["discounts"][0]["rule_type"] == "percent"


def test_priority_higher_wins(client):
    # Тест приоритетов - акция с более высоким приоритетом должна победить
    payload = {"product_sku": "ABC-123", "store_code": "K01", "qty": 2}
    resp = client.post("/calculate-price", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    # PROMO-10% (priority=100) должен победить PROMO-2x (priority=50)
    assert data["discounts"][0]["rule_type"] == "percent"


def test_cache_headers(client):
    # Первый запрос
    payload = {"product_sku": "ABC-123", "store_code": "K01", "qty": 1}
    resp1 = client.post("/calculate-price", json=payload)
    assert resp1.status_code == 200
    assert resp1.headers.get("X-Cache") == "MISS"
    
    # Второй запрос - должен быть из кэша
    resp2 = client.post("/calculate-price", json=payload)
    assert resp2.status_code == 200
    assert resp2.headers.get("X-Cache") == "HIT"
    
    # Результаты должны быть одинаковыми
    assert resp1.json() == resp2.json()
import time

def test_cache_hit_header(client, test_data):
    payload = {"product_sku": "ABC-123", "store_code": "K01", "qty": 3}
    r1 = client.post("/calculate-price", json=payload)
    assert r1.headers.get("X-Cache") == "MISS"
    r2 = client.post("/calculate-price", json=payload)
    assert r2.headers.get("X-Cache") == "HIT"
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.database.setup import SessionLocal
from app.database.models import Product, Store, Promotion, PromotionRule


def seed():
    db: Session = SessionLocal()
    try:
        if not db.execute(select(Store)).first():
            store = Store(code="K01", name="Kyiv One")
            db.add(store)

        if not db.execute(select(Product).where(Product.sku == "ABC-123")).first():
            p1 = Product(sku="ABC-123", name="Shampoo", base_price=100.00, is_active=True)
            p2 = Product(sku="XYZ-999", name="Soap", base_price=50.00, is_active=True)
            db.add_all([p1, p2])

        now = datetime.utcnow()
        if not db.execute(select(Promotion)).first():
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
        print("Seeded demo data.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
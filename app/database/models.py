from sqlalchemy import (
    Column,
    Index,
    Integer,
    String,
    Numeric,
    Boolean,
    DateTime,
    ForeignKey,
    JSON,
    CheckConstraint,
)
from sqlalchemy.orm import relationship
from app.database.setup import Base

class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True)
    sku = Column(String(64), nullable=False, unique=True)
    name = Column(String(255), nullable=False)
    base_price = Column(Numeric(12, 2), nullable=False)
    is_active = Column(Boolean, nullable=False, default=True)

Index("ix_products_sku_active", Product.sku, Product.is_active)

class Store(Base):
    __tablename__ = "stores"

    id = Column(Integer, primary_key=True)
    code = Column(String(32), nullable=False, unique=True)
    name = Column(String(255), nullable=False)

Index("ix_stores_code", Store.code)

class Promotion(Base):
    __tablename__ = "promotions"

    id = Column(Integer, primary_key=True)
    name = Column(String(255), nullable=False)
    starts_at = Column(DateTime, nullable=False)
    ends_at = Column(DateTime, nullable=False)
    is_active = Column(Boolean, nullable=False, default=True)
    priority = Column(Integer, nullable=False, default=0)

    rules = relationship("PromotionRule", back_populates="promotion", cascade="all, delete-orphan")

Index("ix_promotions_active_window_prio", Promotion.is_active, Promotion.starts_at, Promotion.ends_at, Promotion.priority)

class PromotionRule(Base):
    __tablename__ = "promotion_rules"

    id = Column(Integer, primary_key=True)
    promotion_id = Column(Integer, ForeignKey("promotions.id", ondelete="CASCADE"), nullable=False)

    # type: one of [percent, fixed, bundle]
    type = Column(String(16), nullable=False)
    value = Column(Numeric(12, 2), nullable=False)  # discount value
    selector = Column(JSON, nullable=False, default={})

    promotion = relationship("Promotion", back_populates="rules")

    __table_args__ = (
        CheckConstraint("type IN ('percent', 'fixed', 'bundle')", name="ck_promotion_rules_type"),
    )

Index("ix_promotion_rules_promotion_id", PromotionRule.promotion_id)
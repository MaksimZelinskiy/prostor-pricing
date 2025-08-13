"""
Сервис для расчета цен с использованием ООП подхода.
Демонстрирует принципы SOLID и чистой архитектуры.
"""

import json
from datetime import datetime, timezone
from decimal import Decimal
from typing import Dict, List, Tuple, Optional

from fastapi import HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.cache import get_client, cache_key
from app.config import settings
from app.database.models import Product, Store, Promotion, PromotionRule
from app.schemas import PriceCalcResponse, DiscountLine
from app.logger import get_logger


class PromotionRuleType:
    """Типы правил акций - константы для избежания магических строк"""
    PERCENT = "percent"
    FIXED = "fixed"
    BUNDLE = "bundle"
    
    ALL_TYPES = (PERCENT, FIXED, BUNDLE)


class PromotionSelector:
    """Класс для работы с селекторами акций - Single Responsibility Principle"""
    
    def __init__(self, selector: Dict):
        self.selector = selector or {}
    
    def matches(self, product: Product, store: Store, qty: int) -> bool:
        """Проверяет, подходит ли акция для товара/магазина/количества"""
        if not self.selector:
            return True
            
        if "sku" in self.selector and str(self.selector["sku"]).strip() != product.sku:
            return False
            
        if "store_id" in self.selector and int(self.selector["store_id"]) != store.id:
            return False
            
        if "store_code" in self.selector and str(self.selector["store_code"]).strip() != store.code:
            return False
            
        if "min_qty" in self.selector and int(self.selector["min_qty"]) > qty:
            return False
            
        return True


class DiscountCalculator:
    """Класс для расчета скидок - Single Responsibility Principle"""
    
    @staticmethod
    def calculate_discount_amount(base_price: Decimal, qty: int, rule: PromotionRule) -> Decimal:
        """Возвращает СУММУ скидки по строке (на всё количество)."""
        line_total = (base_price * qty).quantize(Decimal("0.01"))
        value = Decimal(rule.value).quantize(Decimal("0.01"))
        rule_type = rule.type

        if rule_type == PromotionRuleType.PERCENT:
            amount = (line_total * value / Decimal(100)).quantize(Decimal("0.01"))
        elif rule_type == PromotionRuleType.FIXED:
            # трактуем как фикс на единицу товара
            amount = (value * qty).quantize(Decimal("0.01"))
        elif rule_type == PromotionRuleType.BUNDLE:
            # bundle активируется через selector[min_qty]; value — фикс на всё количество, либо, если mode="percent", то процент
            mode = str(rule.selector.get("mode", "fixed")).lower()
            if rule.selector.get("min_qty") and int(rule.selector["min_qty"]) > qty:
                return Decimal("0.00")
            if mode == "percent":
                amount = (line_total * value / Decimal(100)).quantize(Decimal("0.01"))
            else:
                amount = value.quantize(Decimal("0.01"))
        else:
            amount = Decimal("0.00")

        if amount < 0:
            amount = Decimal("0.00")
        if amount > line_total:
            amount = line_total
            
        return amount


class PromotionManager:
    """Класс для управления акциями - Single Responsibility Principle"""
    
    def __init__(self, session: Session):
        self.session = session
        self.logger = get_logger(__name__)
    
    def get_active_promotions(self, now: datetime) -> List[Promotion]:
        """Получает активные акции, отсортированные по приоритету"""
        return self.session.execute(
            select(Promotion).where(
                Promotion.is_active.is_(True),
                Promotion.starts_at <= now,
                Promotion.ends_at >= now,
            ).order_by(Promotion.priority.desc())
        ).scalars().all()
    
    def find_applicable_promotions(self, product: Product, store: Store, qty: int, now: datetime) -> List[Tuple[Promotion, PromotionRule, Decimal]]:
        """Находит применимые акции с лучшими правилами"""
        promotions = self.get_active_promotions(now)
        applicable = []
        
        for promotion in promotions:
            best_amount = Decimal("0.00")
            best_rule = None
            
            for rule in promotion.rules:
                if rule.type not in PromotionRuleType.ALL_TYPES:
                    continue
                    
                selector = PromotionSelector(rule.selector)
                if not selector.matches(product, store, qty):
                    continue
                    
                amount = DiscountCalculator.calculate_discount_amount(
                    Decimal(product.base_price), qty, rule
                )
                
                if amount > best_amount:
                    best_amount = amount
                    best_rule = rule
                    
            if best_rule and best_amount > 0:
                applicable.append((promotion, best_rule, best_amount))
                
        return applicable
    
    def resolve_conflicts(self, applicable: List[Tuple[Promotion, PromotionRule, Decimal]]) -> Tuple[Optional[Promotion], Optional[PromotionRule], Decimal]:
        """Разрешает конфликты между акциями одинакового приоритета"""
        if not applicable:
            return None, None, Decimal("0.00")
            
        # Находим максимальный приоритет среди применимых
        top_priority = max(p.priority for p, _, _ in applicable)
        top_bucket = [(p, r, a) for (p, r, a) in applicable if p.priority == top_priority]
        
        if len(top_bucket) > 1:
            # Конфликт: пересекающиеся промо одинакового приоритета
            conflicting_promos = [f"{p.name}(id={p.id})" for p, _, _ in top_bucket]
            self.logger.warning(
                f"Conflicting promotions detected",
                extra={
                    "priority": top_priority,
                    "conflicting_promos": conflicting_promos,
                }
            )
            raise HTTPException(
                status_code=409, 
                detail=f"conflicting promotions with equal priority {top_priority}: {', '.join(conflicting_promos)}"
            )
            
        chosen_promo, chosen_rule, chosen_amount = top_bucket[0]
        self.logger.info(
            f"Promotion selected",
            extra={
                "promotion_id": chosen_promo.id,
                "promotion_name": chosen_promo.name,
                "priority": chosen_promo.priority,
                "discount_amount": float(chosen_amount),
            }
        )
        return chosen_promo, chosen_rule, chosen_amount


class CacheManager:
    """Класс для управления кэшем - Single Responsibility Principle"""
    
    def __init__(self):
        self.redis_client = get_client()
    
    def get_cached_result(self, product_sku: str, store_code: str, qty: int) -> Optional[PriceCalcResponse]:
        """Получает результат из кэша"""
        key = cache_key(product_sku, store_code, qty)
        cached = self.redis_client.get(key)
        
        if cached:
            payload = json.loads(cached)
            # Convert string back to datetime
            if 'calculated_at' in payload and isinstance(payload['calculated_at'], str):
                payload['calculated_at'] = datetime.fromisoformat(payload['calculated_at'])
            return PriceCalcResponse(**payload)
            
        return None
    
    def cache_result(self, product_sku: str, store_code: str, qty: int, response: PriceCalcResponse) -> None:
        """Сохраняет результат в кэш"""
        key = cache_key(product_sku, store_code, qty)
        cache_data = response.model_dump()
        # Проверяем, что calculated_at это datetime объект
        if hasattr(cache_data['calculated_at'], 'isoformat'):
            cache_data['calculated_at'] = cache_data['calculated_at'].isoformat()
        self.redis_client.setex(key, settings.CACHE_TTL_SECONDS, json.dumps(cache_data))


class ProductService:
    """Класс для работы с товарами - Single Responsibility Principle"""
    
    def __init__(self, session: Session):
        self.session = session
    
    def get_active_product(self, sku: str) -> Product:
        """Получает активный товар по SKU"""
        product = self.session.execute(
            select(Product).where(Product.sku == sku, Product.is_active.is_(True))
        ).scalar_one_or_none()
        
        if not product:
            raise HTTPException(status_code=404, detail="product not found or inactive")
            
        return product


class StoreService:
    """Класс для работы с магазинами - Single Responsibility Principle"""
    
    def __init__(self, session: Session):
        self.session = session
    
    def get_store(self, code: str) -> Store:
        """Получает магазин по коду"""
        store = self.session.execute(
            select(Store).where(Store.code == code)
        ).scalar_one_or_none()
        
        if not store:
            raise HTTPException(status_code=404, detail="store not found")
            
        return store


class PriceCalculator:
    """Основной класс для расчета цен - Facade Pattern"""
    
    def __init__(self, session: Session):
        self.session = session
        self.product_service = ProductService(session)
        self.store_service = StoreService(session)
        self.promotion_manager = PromotionManager(session)
        self.cache_manager = CacheManager()
    
    def calculate_price(self, product_sku: str, store_code: str, qty: int) -> PriceCalcResponse:
        """Основной метод расчета цены"""
        # Валидация входных данных
        if qty <= 0:
            raise HTTPException(status_code=400, detail="qty must be > 0")
        
        # Проверяем кэш
        cached_result = self.cache_manager.get_cached_result(product_sku, store_code, qty)
        if cached_result:
            return cached_result
        
        # Получаем данные
        product = self.product_service.get_active_product(product_sku)
        store = self.store_service.get_store(store_code)
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        
        # Находим применимые акции
        applicable = self.promotion_manager.find_applicable_promotions(product, store, qty, now)
        chosen_promo, chosen_rule, chosen_amount = self.promotion_manager.resolve_conflicts(applicable)
        
        # Формируем результат
        base_price = Decimal(product.base_price)
        line_total = (base_price * qty).quantize(Decimal("0.01"))
        
        if chosen_promo and chosen_rule:
            discounts = [
                DiscountLine(
                    promotion_id=chosen_promo.id, 
                    rule_type=chosen_rule.type, 
                    amount=float(chosen_amount)
                )
            ]
            applied_ids = [chosen_promo.id]
            total_discount = chosen_amount
        else:
            discounts = []
            applied_ids = []
            total_discount = Decimal("0.00")
        
        final_price = (line_total - total_discount).quantize(Decimal("0.01"))
        if final_price < 0:
            final_price = Decimal("0.00")
        
        response = PriceCalcResponse(
            product_sku=product_sku,
            store_code=store_code,
            qty=qty,
            base_price=float(base_price),
            discounts=discounts,
            final_price=float(final_price),
            applied_promotion_ids=applied_ids,
            calculated_at=datetime.utcnow(),
        )
        
        # Сохраняем в кэш
        self.cache_manager.cache_result(product_sku, store_code, qty, response)
        
        return response


# Функция-обертка для обратной совместимости
def calculate_price(session: Session, product_sku: str, store_code: str, qty: int) -> PriceCalcResponse:
    """Функция-обертка для обратной совместимости с существующим кодом"""
    calculator = PriceCalculator(session)
    return calculator.calculate_price(product_sku, store_code, qty)

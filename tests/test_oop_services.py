"""
Тесты для ООП сервисов.
Демонстрирует тестирование классов и методов.
"""

import pytest
from decimal import Decimal
from unittest.mock import Mock, patch

from app.services.pricing_service import (
    PromotionRuleType,
    PromotionSelector,
    DiscountCalculator,
    PromotionManager,
    CacheManager,
    ProductService,
    StoreService,
    PriceCalculator
)
from app.database.models import Product, Store, Promotion, PromotionRule
from app.schemas import PriceCalcResponse


class TestPromotionRuleType:
    """Тесты для типов правил акций"""
    
    def test_all_types_contains_valid_types(self):
        """Проверяем, что все типы правил корректны"""
        assert PromotionRuleType.PERCENT in PromotionRuleType.ALL_TYPES
        assert PromotionRuleType.FIXED in PromotionRuleType.ALL_TYPES
        assert PromotionRuleType.BUNDLE in PromotionRuleType.ALL_TYPES
        assert len(PromotionRuleType.ALL_TYPES) == 3


class TestPromotionSelector:
    """Тесты для селектора акций"""
    
    def setup_method(self):
        """Подготовка тестовых данных"""
        self.product = Mock(spec=Product)
        self.product.sku = "ABC-123"
        
        self.store = Mock(spec=Store)
        self.store.id = 1
        self.store.code = "K01"
    
    def test_empty_selector_matches_anything(self):
        """Пустой селектор должен подходить ко всему"""
        selector = PromotionSelector({})
        assert selector.matches(self.product, self.store, 1) is True
    
    def test_sku_selector_matches(self):
        """Селектор по SKU должен работать"""
        selector = PromotionSelector({"sku": "ABC-123"})
        assert selector.matches(self.product, self.store, 1) is True
    
    def test_sku_selector_not_matches(self):
        """Селектор по SKU не должен подходить к другому товару"""
        selector = PromotionSelector({"sku": "XYZ-999"})
        assert selector.matches(self.product, self.store, 1) is False
    
    def test_store_id_selector_matches(self):
        """Селектор по ID магазина должен работать"""
        selector = PromotionSelector({"store_id": 1})
        assert selector.matches(self.product, self.store, 1) is True
    
    def test_store_code_selector_matches(self):
        """Селектор по коду магазина должен работать"""
        selector = PromotionSelector({"store_code": "K01"})
        assert selector.matches(self.product, self.store, 1) is True
    
    def test_min_qty_selector_matches(self):
        """Селектор по минимальному количеству должен работать"""
        selector = PromotionSelector({"min_qty": 2})
        assert selector.matches(self.product, self.store, 3) is True
        assert selector.matches(self.product, self.store, 1) is False


class TestDiscountCalculator:
    """Тесты для калькулятора скидок"""
    
    def setup_method(self):
        """Подготовка тестовых данных"""
        self.base_price = Decimal("100.00")
        self.qty = 2
    
    def test_percent_discount_calculation(self):
        """Тест расчета процентной скидки"""
        rule = Mock(spec=PromotionRule)
        rule.type = PromotionRuleType.PERCENT
        rule.value = Decimal("10.00")
        
        amount = DiscountCalculator.calculate_discount_amount(self.base_price, self.qty, rule)
        expected = Decimal("20.00")  # 10% от 200
        assert amount == expected
    
    def test_fixed_discount_calculation(self):
        """Тест расчета фиксированной скидки"""
        rule = Mock(spec=PromotionRule)
        rule.type = PromotionRuleType.FIXED
        rule.value = Decimal("5.00")
        
        amount = DiscountCalculator.calculate_discount_amount(self.base_price, self.qty, rule)
        expected = Decimal("10.00")  # 5 * 2
        assert amount == expected
    
    def test_bundle_discount_calculation_fixed(self):
        """Тест расчета bundle скидки (фиксированная)"""
        rule = Mock(spec=PromotionRule)
        rule.type = PromotionRuleType.BUNDLE
        rule.value = Decimal("15.00")
        rule.selector = {"min_qty": 2, "mode": "fixed"}
        
        amount = DiscountCalculator.calculate_discount_amount(self.base_price, self.qty, rule)
        expected = Decimal("15.00")  # фиксированная скидка
        assert amount == expected
    
    def test_bundle_discount_calculation_percent(self):
        """Тест расчета bundle скидки (процентная)"""
        rule = Mock(spec=PromotionRule)
        rule.type = PromotionRuleType.BUNDLE
        rule.value = Decimal("10.00")
        rule.selector = {"min_qty": 2, "mode": "percent"}
        
        amount = DiscountCalculator.calculate_discount_amount(self.base_price, self.qty, rule)
        expected = Decimal("20.00")  # 10% от 200
        assert amount == expected
    
    def test_bundle_discount_not_applicable(self):
        """Тест bundle скидки, когда количество недостаточно"""
        rule = Mock(spec=PromotionRule)
        rule.type = PromotionRuleType.BUNDLE
        rule.value = Decimal("15.00")
        rule.selector = {"min_qty": 3, "mode": "fixed"}
        
        amount = DiscountCalculator.calculate_discount_amount(self.base_price, self.qty, rule)
        expected = Decimal("0.00")
        assert amount == expected


class TestProductService:
    """Тесты для сервиса товаров"""
    
    def setup_method(self):
        """Подготовка тестовых данных"""
        self.session = Mock()
        self.service = ProductService(self.session)
    
    def test_get_active_product_success(self):
        """Тест успешного получения активного товара"""
        product = Mock(spec=Product)
        self.session.execute.return_value.scalar_one_or_none.return_value = product
        
        result = self.service.get_active_product("ABC-123")
        assert result == product
    
    def test_get_active_product_not_found(self):
        """Тест получения несуществующего товара"""
        self.session.execute.return_value.scalar_one_or_none.return_value = None
        
        with pytest.raises(Exception) as exc_info:
            self.service.get_active_product("NONEXISTENT")
        assert "product not found" in str(exc_info.value)


class TestStoreService:
    """Тесты для сервиса магазинов"""
    
    def setup_method(self):
        """Подготовка тестовых данных"""
        self.session = Mock()
        self.service = StoreService(self.session)
    
    def test_get_store_success(self):
        """Тест успешного получения магазина"""
        store = Mock(spec=Store)
        self.session.execute.return_value.scalar_one_or_none.return_value = store
        
        result = self.service.get_store("K01")
        assert result == store
    
    def test_get_store_not_found(self):
        """Тест получения несуществующего магазина"""
        self.session.execute.return_value.scalar_one_or_none.return_value = None
        
        with pytest.raises(Exception) as exc_info:
            self.service.get_store("NONEXISTENT")
        assert "store not found" in str(exc_info.value)


class TestCacheManager:
    """Тесты для менеджера кэша"""
    
    def setup_method(self):
        """Подготовка тестовых данных"""
        self.redis_client = Mock()
        with patch('app.services.pricing_service.get_client', return_value=self.redis_client):
            self.cache_manager = CacheManager()
    
    def test_get_cached_result_success(self):
        """Тест успешного получения результата из кэша"""
        cached_data = {
            "product_sku": "ABC-123",
            "store_code": "K01",
            "qty": 1,
            "base_price": 100.0,
            "discounts": [],
            "final_price": 100.0,
            "applied_promotion_ids": [],
            "calculated_at": "2025-08-13T22:00:00"
        }
        self.redis_client.get.return_value = '{"product_sku": "ABC-123", "store_code": "K01", "qty": 1, "base_price": 100.0, "discounts": [], "final_price": 100.0, "applied_promotion_ids": [], "calculated_at": "2025-08-13T22:00:00"}'
        
        result = self.cache_manager.get_cached_result("ABC-123", "K01", 1)
        assert isinstance(result, PriceCalcResponse)
        assert result.product_sku == "ABC-123"
    
    def test_get_cached_result_not_found(self):
        """Тест получения результата, которого нет в кэше"""
        self.redis_client.get.return_value = None
        
        result = self.cache_manager.get_cached_result("ABC-123", "K01", 1)
        assert result is None
    
    def test_cache_result(self):
        """Тест сохранения результата в кэш"""
        response = Mock(spec=PriceCalcResponse)
        response.model_dump.return_value = {
            "product_sku": "ABC-123",
            "store_code": "K01",
            "qty": 1,
            "base_price": 100.0,
            "discounts": [],
            "final_price": 100.0,
            "applied_promotion_ids": [],
            "calculated_at": "2025-08-13T22:00:00"
        }
        
        self.cache_manager.cache_result("ABC-123", "K01", 1, response)
        self.redis_client.setex.assert_called_once()


class TestPriceCalculator:
    """Тесты для основного калькулятора цен"""
    
    def setup_method(self):
        """Подготовка тестовых данных"""
        self.session = Mock()
        self.calculator = PriceCalculator(self.session)
    
    def test_calculate_price_invalid_qty(self):
        """Тест расчета с невалидным количеством"""
        with pytest.raises(Exception) as exc_info:
            self.calculator.calculate_price("ABC-123", "K01", 0)
        assert "qty must be > 0" in str(exc_info.value)
    
    def test_calculate_price_success_simple(self):
        """Простой тест успешного расчета цены"""
        # Создаем реальные объекты для тестирования
        product = Mock(spec=Product)
        product.base_price = Decimal("100.00")
        
        store = Mock(spec=Store)
        
        # Мокаем методы сервисов
        self.calculator.product_service.get_active_product = Mock(return_value=product)
        self.calculator.store_service.get_store = Mock(return_value=store)
        self.calculator.cache_manager.get_cached_result = Mock(return_value=None)
        self.calculator.promotion_manager.find_applicable_promotions = Mock(return_value=[])
        self.calculator.promotion_manager.resolve_conflicts = Mock(return_value=(None, None, Decimal("0.00")))
        
        result = self.calculator.calculate_price("ABC-123", "K01", 2)
        
        assert isinstance(result, PriceCalcResponse)
        assert result.product_sku == "ABC-123"
        assert result.store_code == "K01"
        assert result.qty == 2
        assert result.base_price == 100.0
        assert result.final_price == 200.0  # 100 * 2

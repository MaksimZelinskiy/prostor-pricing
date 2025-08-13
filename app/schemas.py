from datetime import datetime
from pydantic import BaseModel, Field, conint, constr, validator
from typing import List, Literal

class PriceCalcRequest(BaseModel):
    product_sku: constr(strip_whitespace=True, min_length=1, max_length=64) = Field(
        ..., 
        description="SKU товара",
        example="ABC-123"
    )
    store_code: constr(strip_whitespace=True, min_length=1, max_length=32) = Field(
        ..., 
        description="Код магазина",
        example="K01"
    )
    qty: conint(strict=True, gt=0, le=10000) = Field(
        ..., 
        description="Количество товара",
        example=3
    )
    
    @validator('product_sku')
    def validate_product_sku(cls, v):
        if not v or v.strip() == '':
            raise ValueError('product_sku cannot be empty')
        return v.strip()
    
    @validator('store_code')
    def validate_store_code(cls, v):
        if not v or v.strip() == '':
            raise ValueError('store_code cannot be empty')
        return v.strip()

class DiscountLine(BaseModel):
    promotion_id: int = Field(..., description="ID акции")
    rule_type: Literal["percent", "fixed", "bundle"] = Field(..., description="Тип правила скидки")
    amount: float = Field(..., description="Сумма скидки")

class PriceCalcResponse(BaseModel):
    product_sku: str = Field(..., description="SKU товара")
    store_code: str = Field(..., description="Код магазина")
    qty: int = Field(..., description="Количество товара")
    base_price: float = Field(..., description="Цена за единицу товара")
    discounts: List[DiscountLine] = Field(..., description="Список примененных скидок")
    final_price: float = Field(..., description="Итоговая цена после применения скидок")
    applied_promotion_ids: List[int] = Field(..., description="ID примененных акций")
    calculated_at: datetime = Field(..., description="Время расчета")
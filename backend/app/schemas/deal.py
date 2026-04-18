from __future__ import annotations

import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict

from app.schemas.product import ProductRead


class DealCreate(BaseModel):
    product_upc: str | None = None
    product_title: str
    product_brand: str | None = None
    product_image_url: str | None = None
    retailer: str
    retailer_url: str
    original_price: float
    clearance_price: float
    store_location: str | None = None


class DealRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    retailer: str
    retailer_url: str
    original_price: float
    clearance_price: float
    discount_pct: float
    in_stock: bool
    store_location: str | None = None
    found_at: datetime
    expires_at: datetime | None = None
    status: str
    product: ProductRead


class DealPurchase(BaseModel):
    quantity: int = 1
    actual_price_paid: float | None = None
    purchase_date: date | None = None
    purchase_retailer: str | None = None
    receipt_image_url: str | None = None
    notes: str | None = None

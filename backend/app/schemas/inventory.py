from __future__ import annotations

import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict

from app.schemas.product import ProductRead


class InventoryBase(BaseModel):
    quantity: int
    purchase_price: float
    purchase_date: date
    purchase_retailer: str | None = None
    receipt_image_url: str | None = None
    condition: str = "new"
    notes: str | None = None


class InventoryUpdate(BaseModel):
    quantity: int | None = None
    purchase_price: float | None = None
    status: str | None = None
    current_platform: str | None = None
    condition: str | None = None
    notes: str | None = None
    receipt_image_url: str | None = None


class InventoryRead(InventoryBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    product_id: uuid.UUID
    sourcing_deal_id: uuid.UUID | None
    status: str
    current_platform: str | None
    created_at: datetime
    updated_at: datetime
    product: ProductRead


class MarketplaceLog(BaseModel):
    list_price: float
    listing_url: str | None = None


class EbayListRequest(BaseModel):
    list_price: float | None = None
    title_override: str | None = None
    auto_escalate: bool = True

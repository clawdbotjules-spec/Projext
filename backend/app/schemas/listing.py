from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ListingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    inventory_id: uuid.UUID
    platform: str
    platform_listing_id: str | None
    listing_url: str | None
    list_price: float
    listed_at: datetime
    sell_by_date: datetime | None
    auto_escalate: bool
    status: str
    views: int
    watchers: int
    price_drops: int
    sold_at: datetime | None
    sold_price: float | None
    net_profit: float | None


class ListingPriceUpdate(BaseModel):
    list_price: float

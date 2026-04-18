from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class FBAShipmentCreate(BaseModel):
    shipment_name: str | None = None
    inventory_ids: list[uuid.UUID]


class FBAShipmentUpdate(BaseModel):
    status: str | None = None
    tracking_number: str | None = None
    shipping_cost: float | None = None


class FBAShipmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    shipment_name: str | None
    status: str
    items: list | None
    total_units: int | None
    estimated_profit: float | None
    shipping_cost: float | None
    tracking_number: str | None
    shipped_at: datetime | None
    received_at: datetime | None
    created_at: datetime


class PrepChecklistItem(BaseModel):
    inventory_id: uuid.UUID
    title: str
    asin: str | None
    fnsku: str | None
    quantity: int
    prep_requirements: list[str]
    label_type: str

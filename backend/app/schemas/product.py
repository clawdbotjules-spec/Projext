from __future__ import annotations

import uuid

from pydantic import BaseModel, ConfigDict


class ProductBase(BaseModel):
    upc: str | None = None
    ean: str | None = None
    asin: str | None = None
    title: str
    brand: str | None = None
    category: str | None = None
    image_url: str | None = None
    weight_oz: float | None = None
    dimensions_inches: dict | None = None
    is_amazon_gated: bool = False
    amazon_category: str | None = None


class ProductRead(ProductBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID

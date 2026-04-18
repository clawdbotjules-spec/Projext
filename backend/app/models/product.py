from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Index, Numeric, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models._mixins import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.inventory import Inventory
    from app.models.price_analysis import PriceAnalysis
    from app.models.sourcing_deal import SourcingDeal


class Product(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "products"
    __table_args__ = (
        Index("ix_products_upc", "upc", unique=True),
        Index("ix_products_asin", "asin"),
    )

    upc: Mapped[str | None] = mapped_column(String(14), unique=True, nullable=True)
    ean: Mapped[str | None] = mapped_column(String(13), nullable=True)
    asin: Mapped[str | None] = mapped_column(String(10), nullable=True)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    brand: Mapped[str | None] = mapped_column(String(255), nullable=True)
    category: Mapped[str | None] = mapped_column(String(255), nullable=True)
    image_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    weight_oz: Mapped[float | None] = mapped_column(Numeric(10, 2), nullable=True)
    dimensions_inches: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    is_amazon_gated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    amazon_category: Mapped[str | None] = mapped_column(String(255), nullable=True)

    sourcing_deals: Mapped[list["SourcingDeal"]] = relationship(
        back_populates="product", cascade="all, delete-orphan"
    )
    inventory_items: Mapped[list["Inventory"]] = relationship(
        back_populates="product", cascade="all, delete-orphan"
    )
    price_analyses: Mapped[list["PriceAnalysis"]] = relationship(
        back_populates="product", cascade="all, delete-orphan"
    )

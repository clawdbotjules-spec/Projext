from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Numeric, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models._mixins import UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.inventory import Inventory
    from app.models.product import Product


DEAL_STATUSES = ("new", "purchased", "skipped", "expired")


class SourcingDeal(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "sourcing_deals"
    __table_args__ = (
        Index("ix_sourcing_deals_retailer_status", "retailer", "status"),
        Index("ix_sourcing_deals_found_at", "found_at"),
    )

    product_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("products.id", ondelete="CASCADE"), nullable=False
    )
    retailer: Mapped[str] = mapped_column(String(50), nullable=False)
    retailer_url: Mapped[str] = mapped_column(Text, nullable=False)
    original_price: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    clearance_price: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    discount_pct: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    in_stock: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    store_location: Mapped[str | None] = mapped_column(String(255), nullable=True)
    found_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="new", nullable=False)

    product: Mapped["Product"] = relationship(back_populates="sourcing_deals")
    inventory_items: Mapped[list["Inventory"]] = relationship(back_populates="sourcing_deal")

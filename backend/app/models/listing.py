from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models._mixins import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.inventory import Inventory


LISTING_PLATFORMS = ("ebay", "marketplace", "amazon_fba")
LISTING_STATUSES = ("active", "sold", "ended", "escalated", "cancelled")


class Listing(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "listings"
    __table_args__ = (
        Index("ix_listings_platform_status", "platform", "status"),
        Index("ix_listings_sell_by_date", "sell_by_date"),
    )

    inventory_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("inventory.id", ondelete="CASCADE"), nullable=False
    )
    platform: Mapped[str] = mapped_column(String(20), nullable=False)
    platform_listing_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    listing_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    list_price: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    listed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    sell_by_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    auto_escalate: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="active", nullable=False)
    views: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    watchers: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    price_drops: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    sold_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    sold_price: Mapped[float | None] = mapped_column(Numeric(10, 2), nullable=True)
    platform_fees: Mapped[float | None] = mapped_column(Numeric(10, 2), nullable=True)
    shipping_cost: Mapped[float | None] = mapped_column(Numeric(10, 2), nullable=True)
    net_profit: Mapped[float | None] = mapped_column(Numeric(10, 2), nullable=True)

    inventory: Mapped["Inventory"] = relationship(back_populates="listings")

from __future__ import annotations

import uuid
from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import Date, ForeignKey, Index, Integer, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models._mixins import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.listing import Listing
    from app.models.product import Product
    from app.models.profit_ledger import ProfitLedger
    from app.models.sourcing_deal import SourcingDeal


# The lifecycle for an inventory unit. Each transition is driven by explicit user
# action or by the Celery escalation task.
INVENTORY_STATUSES = (
    "unlisted",
    "listed_ebay",
    "listed_marketplace",
    "listed_both",
    "sold_ebay",
    "sold_marketplace",
    "sent_to_fba",
    "listed_fba",
    "sold_fba",
    "returned",
    "written_off",
)


class Inventory(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "inventory"
    __table_args__ = (
        Index("ix_inventory_status", "status"),
        Index("ix_inventory_current_platform", "current_platform"),
    )

    product_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("products.id", ondelete="CASCADE"), nullable=False
    )
    sourcing_deal_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sourcing_deals.id", ondelete="SET NULL"), nullable=True
    )
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    purchase_price: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    purchase_date: Mapped[date] = mapped_column(Date, nullable=False)
    purchase_retailer: Mapped[str | None] = mapped_column(String(50), nullable=True)
    receipt_image_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    condition: Mapped[str] = mapped_column(String(20), default="new", nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="unlisted", nullable=False)
    current_platform: Mapped[str | None] = mapped_column(String(20), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    product: Mapped["Product"] = relationship(back_populates="inventory_items")
    sourcing_deal: Mapped["SourcingDeal | None"] = relationship(back_populates="inventory_items")
    listings: Mapped[list["Listing"]] = relationship(
        back_populates="inventory", cascade="all, delete-orphan"
    )
    ledger_entries: Mapped[list["ProfitLedger"]] = relationship(
        back_populates="inventory", cascade="all, delete-orphan"
    )

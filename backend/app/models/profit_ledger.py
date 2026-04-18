from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Index, Numeric, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models._mixins import UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.inventory import Inventory


LEDGER_EVENT_TYPES = (
    "purchase",
    "listing_fee",
    "sale",
    "platform_fee",
    "shipping",
    "fba_fee",
    "refund",
    "write_off",
    "cashback",
    "gift_card_discount",
)


class ProfitLedger(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "profit_ledger"
    __table_args__ = (
        Index("ix_ledger_inventory_event", "inventory_id", "event_type"),
        Index("ix_ledger_event_date", "event_date"),
    )

    inventory_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("inventory.id", ondelete="SET NULL"), nullable=True
    )
    event_type: Mapped[str] = mapped_column(String(30), nullable=False)
    amount: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    platform: Mapped[str | None] = mapped_column(String(20), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    event_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    inventory: Mapped["Inventory | None"] = relationship(back_populates="ledger_entries")

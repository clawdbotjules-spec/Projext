from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Integer, Numeric, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models._mixins import TimestampMixin, UUIDPrimaryKeyMixin


FBA_SHIPMENT_STATUSES = ("planned", "prepping", "shipped", "received", "active")


class FBAShipment(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "fba_shipments"

    shipment_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="planned", nullable=False)
    items: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    total_units: Mapped[int | None] = mapped_column(Integer, nullable=True)
    estimated_profit: Mapped[float | None] = mapped_column(Numeric(10, 2), nullable=True)
    shipping_cost: Mapped[float | None] = mapped_column(Numeric(10, 2), nullable=True)
    tracking_number: Mapped[str | None] = mapped_column(String(100), nullable=True)
    shipped_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    received_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models._mixins import UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.product import Product


class PriceAnalysis(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "price_analysis"

    product_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("products.id", ondelete="CASCADE"), nullable=False
    )
    analysis_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    amazon_current_price: Mapped[float | None] = mapped_column(Numeric(10, 2), nullable=True)
    amazon_avg_price_30d: Mapped[float | None] = mapped_column(Numeric(10, 2), nullable=True)
    amazon_avg_price_90d: Mapped[float | None] = mapped_column(Numeric(10, 2), nullable=True)
    amazon_lowest_price_90d: Mapped[float | None] = mapped_column(Numeric(10, 2), nullable=True)
    amazon_sales_rank: Mapped[int | None] = mapped_column(Integer, nullable=True)
    amazon_sales_rank_avg_30d: Mapped[int | None] = mapped_column(Integer, nullable=True)
    amazon_seller_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    amazon_buy_box_price: Mapped[float | None] = mapped_column(Numeric(10, 2), nullable=True)
    amazon_is_buy_box_fba: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    amazon_fba_fees: Mapped[float | None] = mapped_column(Numeric(10, 2), nullable=True)
    amazon_estimated_profit: Mapped[float | None] = mapped_column(Numeric(10, 2), nullable=True)
    amazon_estimated_roi: Mapped[float | None] = mapped_column(Numeric(5, 2), nullable=True)

    ebay_avg_sold_price_30d: Mapped[float | None] = mapped_column(Numeric(10, 2), nullable=True)
    ebay_total_sold_30d: Mapped[int | None] = mapped_column(Integer, nullable=True)
    ebay_avg_shipping: Mapped[float | None] = mapped_column(Numeric(10, 2), nullable=True)
    ebay_estimated_fees: Mapped[float | None] = mapped_column(Numeric(10, 2), nullable=True)
    ebay_estimated_profit: Mapped[float | None] = mapped_column(Numeric(10, 2), nullable=True)
    ebay_estimated_roi: Mapped[float | None] = mapped_column(Numeric(5, 2), nullable=True)

    recommended_platform: Mapped[str | None] = mapped_column(String(20), nullable=True)
    confidence_score: Mapped[float | None] = mapped_column(Numeric(3, 2), nullable=True)
    reasoning: Mapped[str | None] = mapped_column(Text, nullable=True)

    product: Mapped["Product"] = relationship(back_populates="price_analyses")

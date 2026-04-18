from __future__ import annotations

from datetime import date

from pydantic import BaseModel


class SummaryMetrics(BaseModel):
    total_inventory_value: float
    total_expected_revenue: float
    items_listed: int
    items_sold_week: int
    items_sold_month: int
    profit_week: float
    profit_month: float
    average_roi: float
    sell_through_ebay: float
    sell_through_marketplace: float
    sell_through_fba: float


class ProfitPoint(BaseModel):
    date: date
    profit: float
    revenue: float
    cost: float


class PlatformMetric(BaseModel):
    platform: str
    units_sold: int
    revenue: float
    profit: float
    avg_roi: float


class CategoryMetric(BaseModel):
    category: str
    units_sold: int
    profit: float


class ROIBucket(BaseModel):
    bucket: str  # "0-10%", "10-25%", ...
    count: int

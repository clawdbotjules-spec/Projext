from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.inventory import Inventory
from app.models.listing import Listing
from app.models.product import Product
from app.models.profit_ledger import ProfitLedger
from app.schemas.analytics import (
    CategoryMetric,
    PlatformMetric,
    ProfitPoint,
    ROIBucket,
    SummaryMetrics,
)

router = APIRouter()


def _sell_through(db: Session, platform: str) -> float:
    listed = db.execute(
        select(func.count(Listing.id)).where(Listing.platform == platform)
    ).scalar_one()
    sold = db.execute(
        select(func.count(Listing.id)).where(
            Listing.platform == platform, Listing.status == "sold"
        )
    ).scalar_one()
    if not listed:
        return 0.0
    return round(sold / listed * 100, 2)


@router.get("/summary", response_model=SummaryMetrics)
def summary(db: Session = Depends(get_db)) -> SummaryMetrics:
    now = datetime.now(timezone.utc)
    week_ago = now - timedelta(days=7)
    month_ago = now - timedelta(days=30)

    total_value = db.execute(
        select(func.coalesce(func.sum(Inventory.purchase_price * Inventory.quantity), 0))
        .where(Inventory.status.in_(["unlisted", "listed_ebay", "listed_marketplace", "listed_both", "sent_to_fba", "listed_fba"]))
    ).scalar_one()

    expected_revenue = db.execute(
        select(func.coalesce(func.sum(Listing.list_price), 0)).where(Listing.status == "active")
    ).scalar_one()

    items_listed = db.execute(
        select(func.count(Listing.id)).where(Listing.status == "active")
    ).scalar_one()

    items_sold_week = db.execute(
        select(func.count(Listing.id)).where(
            Listing.status == "sold", Listing.sold_at >= week_ago
        )
    ).scalar_one()
    items_sold_month = db.execute(
        select(func.count(Listing.id)).where(
            Listing.status == "sold", Listing.sold_at >= month_ago
        )
    ).scalar_one()

    profit_week = db.execute(
        select(func.coalesce(func.sum(ProfitLedger.amount), 0)).where(
            ProfitLedger.event_date >= week_ago
        )
    ).scalar_one()
    profit_month = db.execute(
        select(func.coalesce(func.sum(ProfitLedger.amount), 0)).where(
            ProfitLedger.event_date >= month_ago
        )
    ).scalar_one()

    sold_rows = db.execute(
        select(Listing.net_profit, Listing.inventory_id).where(Listing.status == "sold")
    ).all()
    rois: list[float] = []
    for net_profit, inventory_id in sold_rows:
        if net_profit is None:
            continue
        inv = db.get(Inventory, inventory_id)
        if inv and inv.purchase_price:
            rois.append(float(net_profit) / float(inv.purchase_price) * 100)
    average_roi = round(sum(rois) / len(rois), 2) if rois else 0.0

    return SummaryMetrics(
        total_inventory_value=float(total_value),
        total_expected_revenue=float(expected_revenue),
        items_listed=items_listed,
        items_sold_week=items_sold_week,
        items_sold_month=items_sold_month,
        profit_week=float(profit_week),
        profit_month=float(profit_month),
        average_roi=average_roi,
        sell_through_ebay=_sell_through(db, "ebay"),
        sell_through_marketplace=_sell_through(db, "marketplace"),
        sell_through_fba=_sell_through(db, "amazon_fba"),
    )


@router.get("/profit", response_model=list[ProfitPoint])
def profit_series(
    start: date | None = Query(None),
    end: date | None = Query(None),
    db: Session = Depends(get_db),
) -> list[ProfitPoint]:
    end = end or date.today()
    start = start or (end - timedelta(days=30))

    rows = db.execute(
        select(
            func.date(ProfitLedger.event_date).label("d"),
            func.coalesce(func.sum(ProfitLedger.amount), 0).label("total"),
        )
        .where(and_(ProfitLedger.event_date >= start, ProfitLedger.event_date <= end))
        .group_by("d")
        .order_by("d")
    ).all()

    cost_rows = dict(
        db.execute(
            select(
                func.date(ProfitLedger.event_date),
                func.coalesce(func.sum(ProfitLedger.amount), 0),
            )
            .where(ProfitLedger.amount < 0)
            .group_by(func.date(ProfitLedger.event_date))
        ).all()
    )
    rev_rows = dict(
        db.execute(
            select(
                func.date(ProfitLedger.event_date),
                func.coalesce(func.sum(ProfitLedger.amount), 0),
            )
            .where(ProfitLedger.amount > 0)
            .group_by(func.date(ProfitLedger.event_date))
        ).all()
    )
    return [
        ProfitPoint(
            date=d,
            profit=float(total),
            revenue=float(rev_rows.get(d, 0)),
            cost=float(cost_rows.get(d, 0)),
        )
        for d, total in rows
    ]


@router.get("/platform", response_model=list[PlatformMetric])
def platform_metrics(db: Session = Depends(get_db)) -> list[PlatformMetric]:
    rows = db.execute(
        select(
            Listing.platform,
            func.count(Listing.id),
            func.coalesce(func.sum(Listing.sold_price), 0),
            func.coalesce(func.sum(Listing.net_profit), 0),
        )
        .where(Listing.status == "sold")
        .group_by(Listing.platform)
    ).all()
    metrics = []
    for platform, units, revenue, profit in rows:
        avg_roi = 0.0
        if revenue:
            avg_roi = round(float(profit) / float(revenue) * 100, 2)
        metrics.append(
            PlatformMetric(
                platform=platform,
                units_sold=units,
                revenue=float(revenue),
                profit=float(profit),
                avg_roi=avg_roi,
            )
        )
    return metrics


@router.get("/categories", response_model=list[CategoryMetric])
def category_metrics(db: Session = Depends(get_db)) -> list[CategoryMetric]:
    buckets: dict[str, dict[str, float]] = defaultdict(lambda: {"units": 0, "profit": 0.0})
    rows = db.execute(
        select(Listing.net_profit, Listing.inventory_id).where(Listing.status == "sold")
    ).all()
    for net_profit, inventory_id in rows:
        inv = db.get(Inventory, inventory_id)
        if not inv:
            continue
        product = db.get(Product, inv.product_id)
        category = product.category if product and product.category else "Uncategorized"
        buckets[category]["units"] += 1
        buckets[category]["profit"] += float(net_profit or 0)
    return [
        CategoryMetric(category=c, units_sold=int(v["units"]), profit=v["profit"])
        for c, v in buckets.items()
    ]


@router.get("/roi", response_model=list[ROIBucket])
def roi_distribution(db: Session = Depends(get_db)) -> list[ROIBucket]:
    buckets = {
        "<0%": 0,
        "0-10%": 0,
        "10-25%": 0,
        "25-50%": 0,
        "50-100%": 0,
        "100%+": 0,
    }
    rows = db.execute(
        select(Listing.net_profit, Listing.inventory_id).where(Listing.status == "sold")
    ).all()
    for net_profit, inventory_id in rows:
        inv = db.get(Inventory, inventory_id)
        if not inv or not inv.purchase_price or net_profit is None:
            continue
        roi = float(net_profit) / float(inv.purchase_price) * 100
        if roi < 0:
            buckets["<0%"] += 1
        elif roi < 10:
            buckets["0-10%"] += 1
        elif roi < 25:
            buckets["10-25%"] += 1
        elif roi < 50:
            buckets["25-50%"] += 1
        elif roi < 100:
            buckets["50-100%"] += 1
        else:
            buckets["100%+"] += 1
    return [ROIBucket(bucket=k, count=v) for k, v in buckets.items()]

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, func, select

from app.celery_app import celery_app
from app.database import SessionLocal
from app.logging_config import get_logger
from app.models.inventory import Inventory
from app.models.listing import Listing
from app.models.profit_ledger import ProfitLedger
from app.models.sourcing_deal import SourcingDeal
from app.notifications.telegram_bot import send_daily_summary

log = get_logger("tasks.reporting")


@celery_app.task
def send_daily_summary_task() -> dict:
    db = SessionLocal()
    try:
        today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        week_ago = today - timedelta(days=7)

        deals_today = db.execute(
            select(func.count(SourcingDeal.id)).where(SourcingDeal.found_at >= today)
        ).scalar_one()
        listed_today = db.execute(
            select(func.count(Listing.id)).where(Listing.listed_at >= today)
        ).scalar_one()
        sold_today = db.execute(
            select(func.count(Listing.id)).where(
                Listing.sold_at >= today, Listing.status == "sold"
            )
        ).scalar_one()
        revenue_today = db.execute(
            select(func.coalesce(func.sum(Listing.sold_price), 0)).where(
                Listing.sold_at >= today
            )
        ).scalar_one()
        profit_today = db.execute(
            select(func.coalesce(func.sum(ProfitLedger.amount), 0)).where(
                ProfitLedger.event_date >= today
            )
        ).scalar_one()

        expiring = db.execute(
            select(func.count(Listing.id)).where(
                Listing.status == "active",
                Listing.sell_by_date <= today + timedelta(days=3),
            )
        ).scalar_one()
        inv_value = db.execute(
            select(func.coalesce(func.sum(Inventory.purchase_price * Inventory.quantity), 0))
            .where(
                Inventory.status.in_(
                    [
                        "unlisted",
                        "listed_ebay",
                        "listed_marketplace",
                        "listed_both",
                        "sent_to_fba",
                        "listed_fba",
                    ]
                )
            )
        ).scalar_one()

        roi = 0.0
        if revenue_today:
            roi = float(profit_today) / float(revenue_today) * 100
        send_daily_summary(
            {
                "deals": deals_today,
                "listed": listed_today,
                "sold": sold_today,
                "revenue": float(revenue_today),
                "profit": float(profit_today),
                "roi": roi,
                "expiring": expiring,
                "inventory_value": float(inv_value),
            }
        )
        return {"ok": True, "sold": sold_today, "profit": float(profit_today)}
    finally:
        db.close()


@celery_app.task
def cleanup_old_deals() -> dict:
    db = SessionLocal()
    try:
        cutoff = datetime.now(timezone.utc) - timedelta(days=30)
        result = db.execute(
            delete(SourcingDeal).where(
                SourcingDeal.status.in_(("skipped", "expired")),
                SourcingDeal.found_at < cutoff,
            )
        )
        db.commit()
        return {"deleted": result.rowcount or 0}
    finally:
        db.close()

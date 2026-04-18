from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.analysis.product_matcher import ProductMatcher
from app.celery_app import celery_app
from app.database import SessionLocal
from app.ebay.ebay_monitor import sync_active_listings
from app.logging_config import get_logger
from app.models.inventory import Inventory
from app.models.listing import Listing
from app.notifications.telegram_bot import send_sold_alert, send_watcher_alert

log = get_logger("tasks.monitoring")

WATCHER_ALERT_THRESHOLD = 3


@celery_app.task
def monitor_ebay_listings() -> dict:
    db = SessionLocal()
    try:
        # Snapshot watcher counts before sync so we can detect new milestones.
        prior = {
            lst.id: lst.watchers
            for lst in db.execute(
                select(Listing).where(Listing.platform == "ebay", Listing.status == "active")
            )
            .scalars()
            .all()
        }
        summary = sync_active_listings(db)

        # Side-effect notifications after sync.
        updated = (
            db.execute(
                select(Listing).where(Listing.platform == "ebay")
            )
            .scalars()
            .all()
        )
        for lst in updated:
            inventory = db.get(Inventory, lst.inventory_id)
            title = inventory.product.title if inventory and inventory.product else "Item"
            prev = prior.get(lst.id, 0)
            if lst.status == "sold" and lst.sold_at and lst.sold_at >= datetime.now(
                timezone.utc
            ) - timedelta(hours=12):
                send_sold_alert(lst, title, platform="eBay")
            elif lst.status == "active" and lst.watchers >= WATCHER_ALERT_THRESHOLD > prev:
                send_watcher_alert(lst, title)
        return summary
    finally:
        db.close()


@celery_app.task
def refresh_price_analysis() -> dict:
    db = SessionLocal()
    matcher = ProductMatcher(db)
    try:
        rows = (
            db.execute(
                select(Inventory).where(
                    Inventory.status.in_(
                        ["unlisted", "listed_ebay", "listed_marketplace", "listed_both"]
                    )
                )
            )
            .scalars()
            .all()
        )
        refreshed = 0
        for inv in rows:
            try:
                matcher.analyze(inv.product, float(inv.purchase_price), force_refresh=True)
                refreshed += 1
            except Exception as exc:  # pragma: no cover
                log.warning("refresh_failed", inventory_id=str(inv.id), error=str(exc))
        db.commit()
        return {"refreshed": refreshed}
    finally:
        db.close()



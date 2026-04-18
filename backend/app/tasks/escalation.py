from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.celery_app import celery_app
from app.database import SessionLocal
from app.ebay.ebay_monitor import apply_auto_price_drops, escalate_expired_listings
from app.logging_config import get_logger
from app.models.inventory import Inventory
from app.models.listing import Listing
from app.notifications.telegram_bot import send_escalation_warning

log = get_logger("tasks.escalation")


@celery_app.task
def check_escalation_deadlines() -> dict:
    db = SessionLocal()
    try:
        now = datetime.now(timezone.utc)
        # Day 13 warnings (between 24 and 48 hours before escalation).
        warn_window_end = now + timedelta(hours=48)
        warn_window_start = now + timedelta(hours=24)
        at_risk = (
            db.execute(
                select(Listing).where(
                    Listing.platform.in_(("ebay", "marketplace")),
                    Listing.status == "active",
                    Listing.auto_escalate.is_(True),
                    Listing.sell_by_date >= warn_window_start,
                    Listing.sell_by_date <= warn_window_end,
                )
            )
            .scalars()
            .all()
        )
        for lst in at_risk:
            inv = db.get(Inventory, lst.inventory_id)
            title = inv.product.title if inv and inv.product else "Item"
            days_left = max(1, int((lst.sell_by_date - now).total_seconds() // 86400))
            send_escalation_warning(lst, title, days_left)

        # Now process actual escalations.
        escalated = escalate_expired_listings(db)
        return {"warnings": len(at_risk), "escalated": len(escalated)}
    finally:
        db.close()


@celery_app.task
def auto_price_drop() -> dict:
    db = SessionLocal()
    try:
        dropped = apply_auto_price_drops(db)
        return {"dropped": dropped}
    finally:
        db.close()

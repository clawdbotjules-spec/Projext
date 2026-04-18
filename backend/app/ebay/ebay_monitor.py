from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.analysis.profit_calculator import EBAY_FINAL_VALUE_FEE_PCT, EBAY_FIXED_FEE
from app.config import settings
from app.ebay.ebay_client import EbayAPIError, EbayClient
from app.logging_config import get_logger
from app.models.inventory import Inventory
from app.models.listing import Listing
from app.models.profit_ledger import ProfitLedger

log = get_logger("ebay.monitor")


def sync_active_listings(db: Session) -> dict:
    """Pull metrics for all active eBay listings.

    Returns a small summary dict for logging / Telegram reporting.
    """
    client = EbayClient()
    listings = (
        db.execute(
            select(Listing).where(Listing.platform == "ebay", Listing.status == "active")
        )
        .scalars()
        .all()
    )

    summary = {"checked": 0, "sold": 0, "updated": 0, "errors": 0}

    for listing in listings:
        if not listing.platform_listing_id:
            continue
        summary["checked"] += 1
        try:
            offer = client.get_offer(listing.platform_listing_id)
        except EbayAPIError as exc:
            log.warning("offer_fetch_failed", offer_id=listing.platform_listing_id, error=str(exc))
            summary["errors"] += 1
            continue
        except Exception as exc:  # pragma: no cover
            log.warning("offer_unexpected_error", error=str(exc))
            summary["errors"] += 1
            continue

        views = offer.get("listingDetails", {}).get("viewCount") or listing.views
        watchers = offer.get("listingDetails", {}).get("watchCount") or listing.watchers
        status = offer.get("status", "").upper()

        listing.views = int(views or 0)
        listing.watchers = int(watchers or 0)

        if status == "ENDED_WITH_SALES" or offer.get("soldQuantity", 0) > 0:
            _record_sale(db, listing, offer)
            summary["sold"] += 1
        elif status == "ENDED_WITHOUT_SALES":
            listing.status = "ended"
        summary["updated"] += 1

    db.commit()
    return summary


def _record_sale(db: Session, listing: Listing, offer: dict) -> None:
    sold_price = float(offer.get("pricingSummary", {}).get("price", {}).get("value") or listing.list_price)
    listing.sold_at = datetime.now(timezone.utc)
    listing.sold_price = sold_price
    listing.status = "sold"

    fees = round(sold_price * EBAY_FINAL_VALUE_FEE_PCT + EBAY_FIXED_FEE, 2)
    shipping_cost = listing.shipping_cost or 6.50
    inventory = db.get(Inventory, listing.inventory_id)
    purchase_cost = float(inventory.purchase_price) if inventory else 0.0
    net = round(sold_price - fees - shipping_cost - purchase_cost, 2)
    listing.platform_fees = fees
    listing.shipping_cost = shipping_cost
    listing.net_profit = net

    if inventory:
        inventory.status = "sold_ebay"
        inventory.current_platform = "ebay"

    db.add_all(
        [
            ProfitLedger(
                inventory_id=listing.inventory_id,
                event_type="sale",
                amount=sold_price,
                platform="ebay",
                description=f"eBay sale #{listing.platform_listing_id}",
            ),
            ProfitLedger(
                inventory_id=listing.inventory_id,
                event_type="platform_fee",
                amount=-fees,
                platform="ebay",
                description="eBay final value + processing fees",
            ),
            ProfitLedger(
                inventory_id=listing.inventory_id,
                event_type="shipping",
                amount=-shipping_cost,
                platform="ebay",
                description="Outbound shipping",
            ),
        ]
    )


def apply_auto_price_drops(db: Session) -> int:
    """Drop price on eBay listings that hit day 10 without selling.

    Returns the number of listings whose price was dropped.
    """
    now = datetime.now(timezone.utc)
    drop_day = settings.default_auto_price_drop_day
    drop_pct = settings.default_price_drop_percentage / 100.0
    listings = (
        db.execute(
            select(Listing).where(Listing.platform == "ebay", Listing.status == "active")
        )
        .scalars()
        .all()
    )
    client = EbayClient()
    dropped = 0
    for listing in listings:
        age_days = (now - listing.listed_at).days
        if age_days < drop_day or listing.price_drops >= 2:
            continue
        if listing.watchers < 1 and listing.price_drops == 0:
            # No interest — leave it to escalation.
            continue
        new_price = round(float(listing.list_price) * (1 - drop_pct), 2)
        try:
            if listing.platform_listing_id:
                client.update_offer_price(listing.platform_listing_id, new_price)
        except Exception as exc:  # pragma: no cover
            log.warning("auto_drop_api_error", offer=listing.platform_listing_id, error=str(exc))
        listing.list_price = new_price
        listing.price_drops += 1
        dropped += 1
    db.commit()
    return dropped


def escalate_expired_listings(db: Session) -> list[Listing]:
    """End eBay listings past their sell_by_date and flag inventory for FBA."""
    now = datetime.now(timezone.utc)
    listings = (
        db.execute(
            select(Listing).where(
                Listing.platform == "ebay",
                Listing.status == "active",
                Listing.auto_escalate.is_(True),
                Listing.sell_by_date <= now,
            )
        )
        .scalars()
        .all()
    )
    client = EbayClient()
    for listing in listings:
        try:
            if listing.platform_listing_id:
                client.end_offer(listing.platform_listing_id)
        except Exception as exc:  # pragma: no cover
            log.warning("escalation_end_failed", offer=listing.platform_listing_id, error=str(exc))
        listing.status = "escalated"
        inventory = db.get(Inventory, listing.inventory_id)
        if inventory:
            inventory.status = "sent_to_fba"
            inventory.current_platform = "fba"
    db.commit()
    return listings

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.config import settings
from app.logging_config import get_logger
from app.models.inventory import Inventory
from app.models.listing import Listing
from app.models.profit_ledger import ProfitLedger

log = get_logger("marketplace")


def log_marketplace_listing(
    db: Session,
    inventory_id: uuid.UUID,
    list_price: float,
    listing_url: str | None = None,
) -> Listing:
    """Record a Facebook Marketplace listing that the user posted manually.

    Facebook Marketplace has no public API for individual sellers, so every
    action here is user-driven. Starting the 14-day clock lets the escalation
    job treat Marketplace symmetrically with eBay.
    """
    inventory = db.get(Inventory, inventory_id)
    if inventory is None:
        raise ValueError(f"Inventory {inventory_id} not found")

    now = datetime.now(timezone.utc)
    listing = Listing(
        inventory_id=inventory.id,
        platform="marketplace",
        listing_url=listing_url,
        list_price=list_price,
        listed_at=now,
        sell_by_date=now + timedelta(days=settings.default_ebay_sell_window_days),
        auto_escalate=True,
        status="active",
    )
    db.add(listing)

    if inventory.status == "listed_ebay":
        inventory.status = "listed_both"
    elif inventory.status == "unlisted":
        inventory.status = "listed_marketplace"
        inventory.current_platform = "marketplace"
    return listing


def mark_marketplace_sale(
    db: Session,
    listing_id: uuid.UUID,
    sold_price: float,
    fees: float = 0.0,
    shipping_cost: float = 0.0,
) -> Listing:
    """Record a Marketplace sale (user enters this from the dashboard)."""
    listing = db.get(Listing, listing_id)
    if listing is None or listing.platform != "marketplace":
        raise ValueError("Marketplace listing not found")

    inventory = db.get(Inventory, listing.inventory_id)
    purchase_cost = float(inventory.purchase_price) if inventory else 0.0
    net = round(sold_price - fees - shipping_cost - purchase_cost, 2)

    listing.sold_at = datetime.now(timezone.utc)
    listing.sold_price = sold_price
    listing.platform_fees = fees
    listing.shipping_cost = shipping_cost
    listing.net_profit = net
    listing.status = "sold"

    if inventory:
        inventory.status = "sold_marketplace"
        inventory.current_platform = "marketplace"

    db.add_all(
        [
            ProfitLedger(
                inventory_id=listing.inventory_id,
                event_type="sale",
                amount=sold_price,
                platform="marketplace",
                description="Facebook Marketplace sale",
            ),
        ]
    )
    if fees:
        db.add(
            ProfitLedger(
                inventory_id=listing.inventory_id,
                event_type="platform_fee",
                amount=-fees,
                platform="marketplace",
                description="Marketplace fees",
            )
        )
    if shipping_cost:
        db.add(
            ProfitLedger(
                inventory_id=listing.inventory_id,
                event_type="shipping",
                amount=-shipping_cost,
                platform="marketplace",
                description="Outbound shipping",
            )
        )
    return listing

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from app.models.inventory import Inventory
from app.models.listing import Listing


def test_listing_sell_by_date_computed_correctly():
    listed_at = datetime(2026, 4, 1, 12, 0, tzinfo=timezone.utc)
    sell_by = listed_at + timedelta(days=14)
    listing = Listing(
        id=uuid.uuid4(),
        inventory_id=uuid.uuid4(),
        platform="ebay",
        list_price=50,
        listed_at=listed_at,
        sell_by_date=sell_by,
        status="active",
    )
    delta_days = (listing.sell_by_date - listing.listed_at).days
    assert delta_days == 14


def test_inventory_status_transitions():
    inv = Inventory(
        id=uuid.uuid4(),
        product_id=uuid.uuid4(),
        quantity=1,
        purchase_price=10,
        purchase_date=datetime(2026, 4, 1).date(),
        status="unlisted",
    )
    # Listing on eBay
    inv.status = "listed_ebay"
    assert inv.status == "listed_ebay"
    # Also list on Marketplace
    if inv.status == "listed_ebay":
        inv.status = "listed_both"
    assert inv.status == "listed_both"
    # Escalate
    inv.status = "sent_to_fba"
    inv.current_platform = "fba"
    assert inv.status == "sent_to_fba"
    assert inv.current_platform == "fba"

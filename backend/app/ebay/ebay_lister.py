from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.analysis.product_matcher import ProductMatcher
from app.config import settings
from app.ebay.ebay_client import EbayAPIError, EbayClient
from app.logging_config import get_logger
from app.models.inventory import Inventory
from app.models.listing import Listing
from app.models.price_analysis import PriceAnalysis

log = get_logger("ebay.lister")

EBAY_CATEGORY_DEFAULT = "171485"  # Other Consumer Electronics; override per product.
EBAY_FULFILLMENT_POLICY_ID = "FLIPENGINE_FULFILLMENT"
EBAY_PAYMENT_POLICY_ID = "FLIPENGINE_PAYMENT"
EBAY_RETURN_POLICY_ID = "FLIPENGINE_RETURN"


def _truncate_title(title: str, max_length: int = 80) -> str:
    if len(title) <= max_length:
        return title
    return title[: max_length - 1].rstrip() + "…"


def _suggest_price(analysis: PriceAnalysis | None, purchase_price: float) -> float:
    if analysis and analysis.ebay_avg_sold_price_30d:
        # list at 93% of avg sold for quick sale
        return round(float(analysis.ebay_avg_sold_price_30d) * 0.93, 2)
    return round(purchase_price * 1.6, 2)


def build_listing_payload(
    inventory: Inventory, title: str, price: float
) -> tuple[str, dict, dict]:
    sku = f"FE-{str(inventory.id)[:12].upper()}"
    product = inventory.product
    inventory_payload = {
        "availability": {
            "shipToLocationAvailability": {"quantity": inventory.quantity}
        },
        "condition": "NEW" if inventory.condition == "new" else "USED_EXCELLENT",
        "product": {
            "title": title,
            "description": (
                f"{product.title}. Brand new in original packaging. "
                "Ships within 1 business day. 30-day returns."
            ),
            "aspects": {
                "Brand": [product.brand or "Unbranded"],
                "Condition": [inventory.condition],
            },
            "imageUrls": [product.image_url] if product.image_url else [],
            "upc": [product.upc] if product.upc else [],
        },
    }
    offer_payload = {
        "sku": sku,
        "marketplaceId": "EBAY_US",
        "format": "FIXED_PRICE",
        "availableQuantity": inventory.quantity,
        "categoryId": EBAY_CATEGORY_DEFAULT,
        "listingDescription": inventory_payload["product"]["description"],
        "listingPolicies": {
            "fulfillmentPolicyId": EBAY_FULFILLMENT_POLICY_ID,
            "paymentPolicyId": EBAY_PAYMENT_POLICY_ID,
            "returnPolicyId": EBAY_RETURN_POLICY_ID,
        },
        "pricingSummary": {"price": {"value": f"{price:.2f}", "currency": "USD"}},
        "merchantLocationKey": "FLIPENGINE_WAREHOUSE",
    }
    return sku, inventory_payload, offer_payload


def auto_create_listing(
    db: Session,
    inventory: Inventory,
    *,
    list_price: float | None = None,
    title_override: str | None = None,
    auto_escalate: bool = True,
) -> Listing:
    """Create and publish an eBay listing for ``inventory``.

    If the eBay API call fails (e.g. credentials missing in dev), we still
    create a local ``Listing`` row so the 14-day clock starts — the user will
    just publish manually and back-fill the platform_listing_id.
    """
    matcher = ProductMatcher(db)
    analysis = matcher.latest_price_analysis(inventory.product)
    price = list_price or _suggest_price(analysis, float(inventory.purchase_price))

    base_title = title_override or " ".join(
        filter(
            None,
            [
                inventory.product.brand,
                inventory.product.title,
            ],
        )
    )
    title = _truncate_title(base_title.strip())

    listed_at = datetime.now(timezone.utc)
    sell_by = listed_at + timedelta(days=settings.default_ebay_sell_window_days)
    listing = Listing(
        inventory_id=inventory.id,
        platform="ebay",
        list_price=price,
        listed_at=listed_at,
        sell_by_date=sell_by,
        auto_escalate=auto_escalate,
        status="active",
    )
    db.add(listing)
    db.flush()

    try:
        client = EbayClient()
        sku, inventory_payload, offer_payload = build_listing_payload(inventory, title, price)
        client.create_inventory_item(sku, inventory_payload)
        offer_id = client.create_offer(offer_payload)
        listing_id = client.publish_offer(offer_id)
        listing.platform_listing_id = offer_id
        listing.listing_url = f"https://www.ebay.com/itm/{listing_id}" if listing_id else None
    except EbayAPIError as exc:
        log.warning("ebay_listing_skipped", inventory_id=str(inventory.id), error=str(exc))
    except Exception as exc:  # pragma: no cover
        log.warning("ebay_listing_error", inventory_id=str(inventory.id), error=str(exc))

    # Update inventory status.
    if inventory.status == "listed_marketplace":
        inventory.status = "listed_both"
    else:
        inventory.status = "listed_ebay"
    inventory.current_platform = "ebay" if inventory.current_platform != "marketplace" else "ebay"
    return listing

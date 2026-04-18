from __future__ import annotations

from dataclasses import dataclass


EBAY_FINAL_VALUE_FEE_PCT = 0.1325  # ~13.25% effective for most categories
EBAY_FIXED_FEE = 0.30
EBAY_DEFAULT_SHIPPING_COST = 6.50

AMAZON_REFERRAL_FEE_PCT = 0.15
AMAZON_FBA_TIER_FEES = {
    "small_standard": 3.86,
    "large_standard": 6.30,
    "small_oversize": 10.50,
    "medium_oversize": 15.00,
    "large_oversize": 20.00,
}
AMAZON_INBOUND_COST_PER_OZ = 0.05


@dataclass
class EbayProfitResult:
    sold_price: float
    purchase_price: float
    shipping_cost: float
    platform_fees: float
    profit: float
    roi: float


@dataclass
class FBAProfitResult:
    buy_box_price: float
    purchase_price: float
    referral_fee: float
    fulfillment_fee: float
    inbound_shipping: float
    profit: float
    roi: float


def estimate_shipping_cost(weight_oz: float | None, dimensions: dict | None = None) -> float:
    """Rough eBay shipping estimate.

    Uses a simple weight-based lookup that approximates USPS Ground Advantage +
    eBay's Standard Envelope.
    """
    if not weight_oz:
        return EBAY_DEFAULT_SHIPPING_COST
    weight_lb = weight_oz / 16.0
    if weight_lb < 0.25:
        return 4.50
    if weight_lb < 1:
        return 6.00
    if weight_lb < 2:
        return 8.50
    if weight_lb < 5:
        return 12.00
    if weight_lb < 10:
        return 18.00
    return 25.00 + (weight_lb - 10) * 1.50


def _fba_size_tier(weight_oz: float | None, dimensions: dict | None) -> str:
    weight_lb = (weight_oz or 10) / 16.0
    longest = 0.0
    median = 0.0
    shortest = 0.0
    if dimensions:
        try:
            dims = sorted(
                [
                    float(dimensions.get("length", 0)),
                    float(dimensions.get("width", 0)),
                    float(dimensions.get("height", 0)),
                ],
                reverse=True,
            )
            longest, median, shortest = dims
        except (TypeError, ValueError):
            pass
    if weight_lb <= 1 and longest <= 15 and median <= 12 and shortest <= 0.75:
        return "small_standard"
    if weight_lb <= 20 and longest <= 18:
        return "large_standard"
    if weight_lb <= 70 and longest <= 60:
        return "small_oversize"
    if weight_lb <= 150:
        return "medium_oversize"
    return "large_oversize"


def calculate_ebay_profit(
    *,
    sold_price: float,
    purchase_price: float,
    weight_oz: float | None = None,
    dimensions: dict | None = None,
    shipping_override: float | None = None,
) -> EbayProfitResult:
    shipping = (
        shipping_override
        if shipping_override is not None
        else estimate_shipping_cost(weight_oz, dimensions)
    )
    fees = sold_price * EBAY_FINAL_VALUE_FEE_PCT + EBAY_FIXED_FEE
    profit = sold_price - purchase_price - fees - shipping
    roi = (profit / purchase_price * 100) if purchase_price else 0.0
    return EbayProfitResult(
        sold_price=round(sold_price, 2),
        purchase_price=round(purchase_price, 2),
        shipping_cost=round(shipping, 2),
        platform_fees=round(fees, 2),
        profit=round(profit, 2),
        roi=round(roi, 2),
    )


def calculate_fba_profit(
    *,
    buy_box_price: float,
    purchase_price: float,
    weight_oz: float | None = None,
    dimensions: dict | None = None,
) -> FBAProfitResult:
    referral = buy_box_price * AMAZON_REFERRAL_FEE_PCT
    tier = _fba_size_tier(weight_oz, dimensions)
    fulfillment = AMAZON_FBA_TIER_FEES[tier]
    inbound = (weight_oz or 10) * AMAZON_INBOUND_COST_PER_OZ
    profit = buy_box_price - purchase_price - referral - fulfillment - inbound
    roi = (profit / purchase_price * 100) if purchase_price else 0.0
    return FBAProfitResult(
        buy_box_price=round(buy_box_price, 2),
        purchase_price=round(purchase_price, 2),
        referral_fee=round(referral, 2),
        fulfillment_fee=round(fulfillment, 2),
        inbound_shipping=round(inbound, 2),
        profit=round(profit, 2),
        roi=round(roi, 2),
    )

from __future__ import annotations

from app.analysis.profit_calculator import (
    calculate_ebay_profit,
    calculate_fba_profit,
    estimate_shipping_cost,
)


def test_ebay_profit_basic():
    r = calculate_ebay_profit(sold_price=50.0, purchase_price=20.0, weight_oz=16)
    # fees ~ 50*0.1325 + 0.30 = 6.925; shipping for 1lb ≈ 8.50; profit ~ 50 - 20 - 6.925 - 8.50 = 14.575
    assert r.sold_price == 50.0
    assert r.profit > 0
    assert r.roi > 0


def test_ebay_profit_negative_when_expensive():
    r = calculate_ebay_profit(sold_price=25.0, purchase_price=24.0, weight_oz=10)
    assert r.profit < 0


def test_fba_profit_small_standard():
    r = calculate_fba_profit(
        buy_box_price=40.0,
        purchase_price=15.0,
        weight_oz=8,
        dimensions={"length": 10, "width": 6, "height": 0.5},
    )
    # referral 40*0.15=6, small_standard fee 3.86, inbound 0.05*8=0.40
    # profit = 40 - 15 - 6 - 3.86 - 0.40 = 14.74
    assert abs(r.profit - 14.74) < 0.01
    assert r.roi > 90


def test_estimate_shipping_scales_with_weight():
    assert estimate_shipping_cost(None) == 6.50
    assert estimate_shipping_cost(4) == 6.00  # quarter pound
    assert estimate_shipping_cost(48) == 12.00  # 3 lb
    assert estimate_shipping_cost(200) > 20  # heavy

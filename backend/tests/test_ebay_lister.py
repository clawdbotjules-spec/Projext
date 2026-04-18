from __future__ import annotations

import uuid
from datetime import date

from app.ebay.ebay_lister import _suggest_price, _truncate_title, build_listing_payload
from app.models.inventory import Inventory
from app.models.price_analysis import PriceAnalysis
from app.models.product import Product


def test_truncate_title_respects_80_chars():
    long = "A" * 120
    assert len(_truncate_title(long)) == 80


def test_suggest_price_uses_ebay_avg_when_available():
    analysis = PriceAnalysis(
        id=uuid.uuid4(), product_id=uuid.uuid4(), ebay_avg_sold_price_30d=50.0
    )
    price = _suggest_price(analysis, purchase_price=20)
    assert 46 <= price <= 47  # 50 * 0.93 = 46.5


def test_suggest_price_falls_back_to_markup():
    price = _suggest_price(None, purchase_price=20)
    assert price == 32.0  # 20 * 1.6


def test_build_listing_payload_structure():
    product = Product(
        id=uuid.uuid4(), title="Ninja Air Fryer", brand="Ninja", upc="123456789012"
    )
    inventory = Inventory(
        id=uuid.uuid4(),
        product_id=product.id,
        quantity=3,
        purchase_price=25,
        purchase_date=date.today(),
        condition="new",
    )
    inventory.product = product
    sku, inv_payload, offer_payload = build_listing_payload(inventory, "Ninja Air Fryer AF100", 49.99)
    assert sku.startswith("FE-")
    assert inv_payload["availability"]["shipToLocationAvailability"]["quantity"] == 3
    assert inv_payload["product"]["upc"] == ["123456789012"]
    assert offer_payload["pricingSummary"]["price"]["value"] == "49.99"
    assert offer_payload["availableQuantity"] == 3

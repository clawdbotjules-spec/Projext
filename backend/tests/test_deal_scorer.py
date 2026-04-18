from __future__ import annotations

import uuid

from app.analysis.deal_scorer import score_deal
from app.models.price_analysis import PriceAnalysis
from app.models.product import Product


def _make_product(**kwargs) -> Product:
    p = Product(id=uuid.uuid4(), title="Test Product", **kwargs)
    return p


def _make_analysis(**kwargs) -> PriceAnalysis:
    return PriceAnalysis(id=uuid.uuid4(), product_id=uuid.uuid4(), **kwargs)


def test_high_roi_deal_scores_high_and_recommends_listing():
    product = _make_product()
    analysis = _make_analysis(
        ebay_estimated_profit=20,
        ebay_estimated_roi=80,
        ebay_total_sold_30d=15,
        amazon_estimated_profit=25,
        amazon_estimated_roi=100,
        amazon_sales_rank=5000,
        amazon_seller_count=3,
        amazon_current_price=30,
        amazon_avg_price_90d=30,
    )
    score = score_deal(product, analysis, purchase_price=25)
    assert score.score >= 70
    assert score.recommended_platform in {"ebay_first", "fba_direct"}


def test_low_roi_deal_recommends_skip():
    product = _make_product()
    analysis = _make_analysis(
        ebay_estimated_profit=1,
        ebay_estimated_roi=5,
        ebay_total_sold_30d=0,
        amazon_estimated_profit=0,
        amazon_estimated_roi=0,
        amazon_sales_rank=500_000,
        amazon_seller_count=25,
    )
    score = score_deal(product, analysis, purchase_price=20)
    assert score.recommended_platform == "skip"


def test_gated_product_forces_ebay():
    product = _make_product(is_amazon_gated=True)
    analysis = _make_analysis(
        ebay_estimated_profit=10,
        ebay_estimated_roi=50,
        amazon_estimated_profit=25,
        amazon_estimated_roi=100,
        amazon_sales_rank=5000,
    )
    score = score_deal(product, analysis, purchase_price=20)
    assert score.recommended_platform == "ebay_first"

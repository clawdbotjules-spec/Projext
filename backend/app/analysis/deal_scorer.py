from __future__ import annotations

from dataclasses import dataclass

from app.models.price_analysis import PriceAnalysis
from app.models.product import Product


@dataclass
class DealScore:
    score: int  # 0-100
    recommended_platform: str  # "ebay_first" | "fba_direct" | "skip"
    confidence: float  # 0.00-1.00
    reasoning: str


def _clamp(value: float, low: float = 0, high: float = 100) -> float:
    return max(low, min(high, value))


def score_deal(
    product: Product,
    analysis: PriceAnalysis,
    purchase_price: float,
    *,
    min_roi: float = 30.0,
    min_profit: float = 5.0,
    max_sales_rank: int = 250_000,
) -> DealScore:
    reasons: list[str] = []
    score: float = 0.0

    ebay_roi = float(analysis.ebay_estimated_roi or 0)
    fba_roi = float(analysis.amazon_estimated_roi or 0)
    ebay_profit = float(analysis.ebay_estimated_profit or 0)
    fba_profit = float(analysis.amazon_estimated_profit or 0)
    best_roi = max(ebay_roi, fba_roi)
    best_profit = max(ebay_profit, fba_profit)

    # ROI (35 pts)
    roi_score = _clamp(best_roi / 100.0 * 35, 0, 35)
    score += roi_score
    reasons.append(f"Best ROI {best_roi:.1f}% → +{roi_score:.0f} pts")

    # Profit in dollars (15 pts)
    profit_score = _clamp(best_profit / 30.0 * 15, 0, 15)
    score += profit_score
    reasons.append(f"Est. profit ${best_profit:.2f} → +{profit_score:.0f} pts")

    # Sales rank (20 pts) - lower is faster-selling
    rank = analysis.amazon_sales_rank or analysis.amazon_sales_rank_avg_30d
    if rank:
        rank_score = _clamp((1 - min(rank, max_sales_rank) / max_sales_rank) * 20, 0, 20)
        score += rank_score
        reasons.append(f"Amazon rank #{rank:,} → +{rank_score:.0f} pts")
    else:
        reasons.append("No Amazon rank available")

    # eBay velocity (10 pts)
    velocity = analysis.ebay_total_sold_30d or 0
    vel_score = _clamp(velocity / 20.0 * 10, 0, 10)
    score += vel_score
    reasons.append(f"{velocity} eBay sales (30d) → +{vel_score:.0f} pts")

    # Seller competition (10 pts) — fewer is better, Amazon itself is a red flag
    sellers = analysis.amazon_seller_count or 0
    if sellers:
        seller_score = _clamp(10 - min(sellers, 10), 0, 10)
        score += seller_score
        reasons.append(f"{sellers} Amazon sellers → +{seller_score:.0f} pts")

    # Amazon-as-seller penalty
    if analysis.amazon_is_buy_box_fba is False:
        reasons.append("Buy Box is NOT FBA (good)")
    amazon_selling = False
    if hasattr(analysis, "raw") and isinstance(analysis.raw, dict):
        amazon_selling = analysis.raw.get("is_amazon_selling", False)
    if amazon_selling:
        score -= 20
        reasons.append("Amazon is selling → -20 pts")

    # Gating penalty
    if product.is_amazon_gated:
        reasons.append("Amazon gated for this brand → eBay-only")

    # Price stability (10 pts)
    if analysis.amazon_avg_price_90d and analysis.amazon_current_price:
        stability = float(analysis.amazon_current_price) / float(analysis.amazon_avg_price_90d)
        if 0.9 <= stability <= 1.1:
            score += 10
            reasons.append("Stable 90d price → +10 pts")
        elif stability < 0.8:
            score -= 10
            reasons.append("Price trending down (tank risk) → -10 pts")

    final_score = int(round(_clamp(score, 0, 100)))

    # Recommendation logic
    recommendation = "skip"
    confidence = 0.4
    if best_roi < min_roi or best_profit < min_profit:
        recommendation = "skip"
        confidence = 0.85
    elif product.is_amazon_gated or ebay_roi >= fba_roi * 0.9:
        recommendation = "ebay_first"
        confidence = min(0.95, 0.5 + final_score / 200.0)
    else:
        recommendation = "fba_direct" if fba_roi > ebay_roi + 15 else "ebay_first"
        confidence = min(0.95, 0.5 + final_score / 200.0)

    return DealScore(
        score=final_score,
        recommended_platform=recommendation,
        confidence=round(confidence, 2),
        reasoning=" | ".join(reasons),
    )

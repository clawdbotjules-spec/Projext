from __future__ import annotations

import httpx

from app.analysis.deal_scorer import DealScore
from app.config import settings
from app.logging_config import get_logger
from app.models.listing import Listing
from app.models.price_analysis import PriceAnalysis
from app.models.product import Product
from app.models.sourcing_deal import SourcingDeal

log = get_logger("telegram")


TELEGRAM_API = "https://api.telegram.org"


def _send(text: str, reply_markup: dict | None = None) -> None:
    token = settings.telegram_bot_token
    chat_id = settings.telegram_chat_id
    if not (token and chat_id):
        log.info("telegram_skipped_no_credentials", message=text[:60])
        return
    payload: dict = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
    }
    if reply_markup:
        payload["reply_markup"] = reply_markup
    try:
        resp = httpx.post(
            f"{TELEGRAM_API}/bot{token}/sendMessage", json=payload, timeout=20
        )
        if resp.status_code != 200:
            log.warning("telegram_send_failed", status=resp.status_code, body=resp.text[:200])
    except Exception as exc:  # pragma: no cover
        log.warning("telegram_send_error", error=str(exc))


def send_message(text: str) -> None:
    _send(text)


def send_deal_alert(
    deal: SourcingDeal, product: Product, analysis: PriceAnalysis | None, score: DealScore
) -> None:
    retailer = deal.retailer.replace("_", " ").title()
    ebay_profit = float(analysis.ebay_estimated_profit or 0) if analysis else 0
    ebay_roi = float(analysis.ebay_estimated_roi or 0) if analysis else 0
    fba_profit = float(analysis.amazon_estimated_profit or 0) if analysis else 0
    fba_roi = float(analysis.amazon_estimated_roi or 0) if analysis else 0
    rank = analysis.amazon_sales_rank if analysis else None
    sellers = analysis.amazon_seller_count if analysis else None

    emoji = "🔥" if score.score >= 80 else "⚡" if score.score >= 60 else "✨"
    text = (
        f"{emoji} <b>DEAL FOUND — score {score.score}/100</b>\n"
        f"<b>{product.title}</b>\n"
        f"Retailer: {retailer}\n"
        f"Price: ${deal.clearance_price} (was ${deal.original_price} — "
        f"{deal.discount_pct:.0f}% off)\n\n"
        f"eBay avg sold: "
        f"{f'${analysis.ebay_avg_sold_price_30d:.2f}' if analysis and analysis.ebay_avg_sold_price_30d else 'n/a'}"
        f" → profit ${ebay_profit:.2f} ({ebay_roi:.0f}% ROI)\n"
        f"Amazon price: "
        f"{f'${analysis.amazon_buy_box_price:.2f}' if analysis and analysis.amazon_buy_box_price else 'n/a'}"
        f" → FBA profit ${fba_profit:.2f} ({fba_roi:.0f}% ROI)\n"
        f"Rank: {f'#{rank:,}' if rank else 'n/a'} | Sellers: {sellers or 'n/a'}\n\n"
        f"Recommendation: <b>{score.recommended_platform.upper()}</b>\n"
        f"{deal.retailer_url}"
    )
    keyboard = {
        "inline_keyboard": [
            [
                {"text": "✅ Purchased", "callback_data": f"purchase:{deal.id}"},
                {"text": "🚫 Skip", "callback_data": f"skip:{deal.id}"},
            ],
            [{"text": "View Deal", "url": deal.retailer_url}],
        ]
    }
    _send(text, reply_markup=keyboard)


def send_watcher_alert(listing: Listing, product_title: str) -> None:
    _send(
        f"👀 <b>Watcher alert</b>\n{product_title}\n"
        f"Watchers: {listing.watchers} | Views: {listing.views}\n"
        f"Current price: ${listing.list_price}"
    )


def send_sold_alert(listing: Listing, product_title: str, platform: str) -> None:
    net = listing.net_profit or 0
    _send(
        f"💰 <b>SOLD on {platform}</b>\n{product_title}\n"
        f"Sold for ${listing.sold_price} | Fees ${listing.platform_fees or 0:.2f}\n"
        f"<b>Net profit: ${net:.2f}</b>"
    )


def send_escalation_warning(listing: Listing, product_title: str, days_left: int) -> None:
    _send(
        f"⏰ <b>Escalation in {days_left} day(s)</b>\n{product_title}\n"
        f"Platform: {listing.platform}\nListed: ${listing.list_price}"
    )


def send_daily_summary(stats: dict) -> None:
    text = (
        "📊 <b>Daily Summary</b>\n"
        f"Deals found: {stats.get('deals', 0)}\n"
        f"Items listed: {stats.get('listed', 0)}\n"
        f"Items sold: {stats.get('sold', 0)}\n"
        f"Revenue: ${stats.get('revenue', 0):.2f}\n"
        f"Profit: ${stats.get('profit', 0):.2f}\n"
        f"Avg ROI: {stats.get('roi', 0):.1f}%\n"
        f"Approaching escalation: {stats.get('expiring', 0)}\n"
        f"Inventory value: ${stats.get('inventory_value', 0):.2f}"
    )
    _send(text)

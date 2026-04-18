from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.analysis.keepa_client import KeepaClient, KeepaProduct
from app.analysis.profit_calculator import (
    calculate_ebay_profit,
    calculate_fba_profit,
)
from app.ebay.ebay_client import EbayClient
from app.logging_config import get_logger
from app.models.price_analysis import PriceAnalysis
from app.models.product import Product
from app.scrapers.base import DealResult

log = get_logger("analysis.matcher")


class ProductMatcher:
    """Resolve a scraped deal to a canonical Product and enrich with price data.

    The matcher cooperates with the database: it reuses any existing Product
    with the same UPC/ASIN, and reuses a recent PriceAnalysis (<24h old)
    instead of burning Keepa tokens.
    """

    CACHE_MAX_AGE = timedelta(hours=24)

    def __init__(
        self,
        db: Session,
        keepa: KeepaClient | None = None,
        ebay: EbayClient | None = None,
    ) -> None:
        self.db = db
        self.keepa = keepa or KeepaClient()
        self.ebay = ebay or EbayClient()

    def upsert_product_from_deal(self, deal: DealResult) -> Product:
        product: Product | None = None
        if deal.upc:
            product = self.db.execute(
                select(Product).where(Product.upc == deal.upc)
            ).scalar_one_or_none()

        if product is None:
            product = Product(
                upc=deal.upc,
                ean=deal.ean,
                title=deal.title,
                brand=deal.brand,
                category=deal.category,
                image_url=deal.image_url,
            )
            self.db.add(product)
            self.db.flush()
        else:
            # Patch missing fields from the latest scrape.
            product.title = product.title or deal.title
            product.brand = product.brand or deal.brand
            product.image_url = product.image_url or deal.image_url

        return product

    def latest_price_analysis(self, product: Product) -> PriceAnalysis | None:
        cutoff = datetime.now(timezone.utc) - self.CACHE_MAX_AGE
        return self.db.execute(
            select(PriceAnalysis)
            .where(
                PriceAnalysis.product_id == product.id,
                PriceAnalysis.analysis_date >= cutoff,
            )
            .order_by(PriceAnalysis.analysis_date.desc())
            .limit(1)
        ).scalar_one_or_none()

    def analyze(
        self,
        product: Product,
        purchase_price: float,
        force_refresh: bool = False,
    ) -> PriceAnalysis:
        if not force_refresh:
            cached = self.latest_price_analysis(product)
            if cached:
                return cached

        analysis = PriceAnalysis(product_id=product.id)

        # --- Amazon side via Keepa ------------------------------------------
        keepa_product: KeepaProduct | None = None
        try:
            if product.asin:
                keepa_product = self.keepa.lookup_by_asin(product.asin)
            elif product.upc:
                keepa_product = self.keepa.lookup_by_upc(product.upc)
        except Exception as exc:  # pragma: no cover
            log.warning("keepa_lookup_failed", product_id=str(product.id), error=str(exc))

        if keepa_product:
            if not product.asin:
                product.asin = keepa_product.asin
            if not product.weight_oz and keepa_product.weight_g:
                product.weight_oz = round(keepa_product.weight_g / 28.3495, 2)
            if not product.category and keepa_product.category:
                product.category = keepa_product.category

            analysis.amazon_current_price = keepa_product.current_price
            analysis.amazon_avg_price_30d = keepa_product.avg_price_30d
            analysis.amazon_avg_price_90d = keepa_product.avg_price_90d
            analysis.amazon_lowest_price_90d = keepa_product.lowest_price_90d
            analysis.amazon_sales_rank = keepa_product.sales_rank
            analysis.amazon_sales_rank_avg_30d = keepa_product.sales_rank_avg_30d
            analysis.amazon_seller_count = keepa_product.seller_count
            analysis.amazon_buy_box_price = keepa_product.buy_box_price
            analysis.amazon_is_buy_box_fba = keepa_product.buy_box_is_fba

            buy_box = keepa_product.buy_box_price or keepa_product.current_price
            if buy_box:
                fba = calculate_fba_profit(
                    buy_box_price=buy_box,
                    purchase_price=purchase_price,
                    weight_oz=float(product.weight_oz) if product.weight_oz else None,
                    dimensions=product.dimensions_inches,
                )
                analysis.amazon_fba_fees = round(
                    fba.referral_fee + fba.fulfillment_fee + fba.inbound_shipping, 2
                )
                analysis.amazon_estimated_profit = fba.profit
                analysis.amazon_estimated_roi = fba.roi

        # --- eBay side -------------------------------------------------------
        try:
            if product.upc:
                ebay_data = self.ebay.get_sold_comps(upc=product.upc)
            else:
                ebay_data = self.ebay.get_sold_comps(query=product.title)
        except Exception as exc:  # pragma: no cover
            log.warning("ebay_lookup_failed", product_id=str(product.id), error=str(exc))
            ebay_data = {"avg_sold_price": None, "total_sold": 0, "avg_shipping": 0}

        if ebay_data.get("avg_sold_price"):
            avg_price = float(ebay_data["avg_sold_price"])
            analysis.ebay_avg_sold_price_30d = avg_price
            analysis.ebay_total_sold_30d = ebay_data.get("total_sold") or 0
            analysis.ebay_avg_shipping = ebay_data.get("avg_shipping") or 0
            ebay = calculate_ebay_profit(
                sold_price=avg_price * 0.93,  # list at 93% of avg sold for speed
                purchase_price=purchase_price,
                weight_oz=float(product.weight_oz) if product.weight_oz else None,
                dimensions=product.dimensions_inches,
            )
            analysis.ebay_estimated_fees = ebay.platform_fees
            analysis.ebay_estimated_profit = ebay.profit
            analysis.ebay_estimated_roi = ebay.roi

        self.db.add(analysis)
        return analysis

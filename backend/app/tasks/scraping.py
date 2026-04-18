from __future__ import annotations

import asyncio

from sqlalchemy import select

from app.analysis.deal_scorer import score_deal
from app.analysis.product_matcher import ProductMatcher
from app.celery_app import celery_app
from app.config import settings as app_settings
from app.database import SessionLocal
from app.logging_config import get_logger
from app.models.settings import Setting
from app.models.sourcing_deal import SourcingDeal
from app.notifications.telegram_bot import send_deal_alert
from app.scrapers import SCRAPERS
from app.scrapers.base import DealResult, RetailerScraper

log = get_logger("tasks.scraping")


async def _run_scraper(scraper_cls: type[RetailerScraper]) -> list[DealResult]:
    async with scraper_cls() as scraper:
        return await scraper.scrape_clearance()


def _get_setting(db, key: str, default):
    row = db.get(Setting, key)
    if row is None or row.value is None:
        return default
    return row.value


@celery_app.task
def scrape_retailer(retailer: str) -> dict:
    scraper_cls = SCRAPERS.get(retailer)
    if not scraper_cls:
        raise ValueError(f"Unknown retailer: {retailer}")

    results = asyncio.run(_run_scraper(scraper_cls))
    log.info("scrape_complete", retailer=retailer, count=len(results))

    db = SessionLocal()
    min_roi = float(_get_setting(db, "min_roi_threshold", app_settings.default_min_roi))
    min_profit = float(_get_setting(db, "min_profit_per_unit", app_settings.default_min_profit))
    max_rank = int(_get_setting(db, "max_sales_rank", app_settings.default_max_sales_rank))
    try:
        saved = 0
        alerted = 0
        matcher = ProductMatcher(db)
        for res in results:
            try:
                product = matcher.upsert_product_from_deal(res)
                existing = db.execute(
                    select(SourcingDeal).where(
                        SourcingDeal.retailer == res.retailer,
                        SourcingDeal.retailer_url == res.retailer_url,
                        SourcingDeal.status == "new",
                    )
                ).scalar_one_or_none()
                if existing:
                    continue
                deal = SourcingDeal(
                    product_id=product.id,
                    retailer=res.retailer,
                    retailer_url=res.retailer_url,
                    original_price=res.original_price,
                    clearance_price=res.clearance_price,
                    discount_pct=res.discount_pct,
                    in_stock=res.in_stock,
                    store_location=res.store_location,
                    status="new",
                )
                db.add(deal)
                db.flush()
                saved += 1

                # Run analysis + score. Best-effort; if Keepa tokens run out we
                # still keep the deal for manual triage.
                try:
                    analysis = matcher.analyze(product, float(res.clearance_price))
                    score = score_deal(
                        product,
                        analysis,
                        float(res.clearance_price),
                        min_roi=min_roi,
                        min_profit=min_profit,
                        max_sales_rank=max_rank,
                    )
                    analysis.recommended_platform = score.recommended_platform
                    analysis.confidence_score = score.confidence
                    analysis.reasoning = score.reasoning
                    if score.score >= 60:
                        send_deal_alert(deal, product, analysis, score)
                        alerted += 1
                except Exception as exc:  # pragma: no cover - analysis failures
                    log.warning("analysis_failed", error=str(exc))
            except Exception as exc:  # pragma: no cover
                log.warning("deal_persist_failed", error=str(exc))
                db.rollback()
        db.commit()
        return {"retailer": retailer, "found": len(results), "saved": saved, "alerted": alerted}
    finally:
        db.close()


@celery_app.task
def scrape_all_retailers() -> dict:
    db = SessionLocal()
    try:
        enabled = _get_setting(db, "enabled_retailers", list(SCRAPERS.keys()))
    finally:
        db.close()
    summaries: dict[str, dict] = {}
    for retailer in enabled:
        try:
            summaries[retailer] = scrape_retailer(retailer)
        except Exception as exc:  # pragma: no cover
            log.warning("scrape_retailer_failed", retailer=retailer, error=str(exc))
            summaries[retailer] = {"error": str(exc)}
    return summaries

from __future__ import annotations

import re

from selectolax.parser import HTMLParser

from app.logging_config import get_logger
from app.scrapers.base import DealResult, ProductDetails, RetailerScraper

log = get_logger("scrapers.cvs")

CLEARANCE_URL = "https://www.cvs.com/shop/deals/clearance"


class CVSScraper(RetailerScraper):
    retailer = "cvs"

    async def scrape_clearance(self, categories: list[str] | None = None) -> list[DealResult]:
        try:
            resp = await self.fetch(CLEARANCE_URL)
        except Exception as exc:  # pragma: no cover
            log.warning("cvs_fetch_failed", error=str(exc))
            return []
        deals = self._parse(resp.text)
        log.info("cvs_scrape_complete", count=len(deals))
        return deals

    async def check_stock(self, url: str) -> bool:
        try:
            resp = await self.fetch(url)
        except Exception:
            return False
        return "out of stock" not in resp.text.lower()

    async def get_product_details(self, url: str) -> ProductDetails:
        resp = await self.fetch(url)
        tree = HTMLParser(resp.text)
        title = tree.css_first("h1")
        upc_match = re.search(r'"upc":"(\d+)"', resp.text)
        return ProductDetails(
            title=title.text(strip=True) if title else "",
            url=url,
            upc=upc_match.group(1) if upc_match else None,
        )

    def _parse(self, html: str) -> list[DealResult]:
        deals: list[DealResult] = []
        tree = HTMLParser(html)
        for card in tree.css("[data-testid='product-card']"):
            title = card.css_first(".product-card-title")
            price = card.css_first(".sale-price")
            was = card.css_first(".regular-price")
            link = card.css_first("a")
            if not (title and price and was and link):
                continue
            try:
                current = float(re.sub(r"[^\d.]", "", price.text()))
                original = float(re.sub(r"[^\d.]", "", was.text()))
            except ValueError:
                continue
            if original <= current:
                continue
            url = link.attributes.get("href") or ""
            if url.startswith("/"):
                url = f"https://www.cvs.com{url}"
            deals.append(
                DealResult(
                    title=title.text(strip=True),
                    retailer=self.retailer,
                    retailer_url=url,
                    original_price=original,
                    clearance_price=current,
                )
            )
        return deals

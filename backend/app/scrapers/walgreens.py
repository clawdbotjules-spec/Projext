from __future__ import annotations

import re

from selectolax.parser import HTMLParser

from app.logging_config import get_logger
from app.scrapers.base import DealResult, ProductDetails, RetailerScraper

log = get_logger("scrapers.walgreens")

CLEARANCE_URL = "https://www.walgreens.com/store/store/search/N-4000006h/ID=10001-x0-clearance/list.jsp"


class WalgreensScraper(RetailerScraper):
    retailer = "walgreens"

    async def scrape_clearance(self, categories: list[str] | None = None) -> list[DealResult]:
        try:
            resp = await self.fetch(CLEARANCE_URL)
        except Exception as exc:  # pragma: no cover
            log.warning("walgreens_fetch_failed", error=str(exc))
            return []
        deals = self._parse(resp.text)
        log.info("walgreens_scrape_complete", count=len(deals))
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
        upc_match = re.search(r'"upc":"(\d+)"', resp.text) or re.search(r'UPC[^\d]*(\d{12,14})', resp.text)
        return ProductDetails(
            title=title.text(strip=True) if title else "",
            url=url,
            upc=upc_match.group(1) if upc_match else None,
        )

    def _parse(self, html: str) -> list[DealResult]:
        deals: list[DealResult] = []
        tree = HTMLParser(html)
        for card in tree.css(".product__tile") or tree.css("[data-testid='product-tile']"):
            title = card.css_first(".product__title") or card.css_first("[itemprop='name']")
            price = card.css_first(".product__price-new") or card.css_first(".product__price")
            was = card.css_first(".product__price-was")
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
                url = f"https://www.walgreens.com{url}"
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

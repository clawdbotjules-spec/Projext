from __future__ import annotations

import json
import re

from selectolax.parser import HTMLParser

from app.logging_config import get_logger
from app.scrapers.base import DealResult, ProductDetails, RetailerScraper

log = get_logger("scrapers.home_depot")

CLEARANCE_URLS = [
    "https://www.homedepot.com/b/Special-Values/N-5yc1vZ1xh1",
    "https://www.homedepot.com/SpecialBuy/SpecialBuyOfTheDay",
]


class HomeDepotScraper(RetailerScraper):
    retailer = "home_depot"

    async def scrape_clearance(self, categories: list[str] | None = None) -> list[DealResult]:
        deals: list[DealResult] = []
        for url in CLEARANCE_URLS:
            try:
                resp = await self.fetch(url)
            except Exception as exc:  # pragma: no cover
                log.warning("hd_fetch_failed", url=url, error=str(exc))
                continue
            deals.extend(self._parse(resp.text))
        log.info("home_depot_scrape_complete", count=len(deals))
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
        title_el = tree.css_first("h1")
        match = re.search(r'"upc":"(\d+)"', resp.text)
        brand_match = re.search(r'"brandName":"([^"]+)"', resp.text)
        img_match = re.search(r'"mainImageUrl":"([^"]+)"', resp.text)
        return ProductDetails(
            title=title_el.text(strip=True) if title_el else "",
            url=url,
            upc=match.group(1) if match else None,
            brand=brand_match.group(1) if brand_match else None,
            image_url=img_match.group(1).replace("\\u002F", "/") if img_match else None,
        )

    def _parse(self, html: str) -> list[DealResult]:
        deals: list[DealResult] = []
        # Home Depot uses Apollo/React with nested JSON. Look for price blocks.
        for block in re.finditer(
            r'"product":\{(?P<body>[^}]+?"identifiers":\{"productLabel":"(?P<title>[^"]+)")',
            html,
        ):
            title = block.group("title")
            body = block.group("body")
            price_match = re.search(r'"value":([\d.]+)', body)
            was_match = re.search(r'"original":([\d.]+)', body)
            url_match = re.search(r'"canonicalUrl":"([^"]+)"', body)
            if not (price_match and was_match and url_match):
                continue
            try:
                current = float(price_match.group(1))
                original = float(was_match.group(1))
            except ValueError:
                continue
            if original <= current:
                continue
            url = url_match.group(1)
            if url.startswith("/"):
                url = f"https://www.homedepot.com{url}"
            deals.append(
                DealResult(
                    title=title,
                    retailer=self.retailer,
                    retailer_url=url,
                    original_price=original,
                    clearance_price=current,
                )
            )
        return deals

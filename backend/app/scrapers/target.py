from __future__ import annotations

import json
import re

from selectolax.parser import HTMLParser

from app.logging_config import get_logger
from app.scrapers.base import DealResult, ProductDetails, RetailerScraper

log = get_logger("scrapers.target")

CLEARANCE_URL = "https://www.target.com/c/clearance/-/N-5q0ga"


class TargetScraper(RetailerScraper):
    retailer = "target"

    async def scrape_clearance(self, categories: list[str] | None = None) -> list[DealResult]:
        urls = [CLEARANCE_URL]
        if categories:
            urls.extend(
                [f"https://www.target.com/c/clearance-{cat}/-/N-5q0ga" for cat in categories]
            )
        deals: list[DealResult] = []
        for url in urls:
            try:
                resp = await self.fetch(url)
            except Exception as exc:  # pragma: no cover
                log.warning("target_fetch_failed", url=url, error=str(exc))
                continue
            deals.extend(self._parse_products(resp.text))
        log.info("target_scrape_complete", count=len(deals))
        return deals

    async def check_stock(self, url: str) -> bool:
        try:
            resp = await self.fetch(url)
        except Exception:
            return False
        lower = resp.text.lower()
        return "out of stock" not in lower

    async def get_product_details(self, url: str) -> ProductDetails:
        resp = await self.fetch(url)
        tree = HTMLParser(resp.text)
        title_el = tree.css_first("h1") or tree.css_first("[data-test='product-title']")
        title = title_el.text(strip=True) if title_el else ""
        upc = None
        brand = None
        image = None
        # Target embeds product JSON in a redux store script.
        json_match = re.search(r'"tcin":"(\d+)"', resp.text)
        tcin = json_match.group(1) if json_match else None
        ld_match = re.search(
            r'<script type="application/ld\+json">(.*?)</script>', resp.text, flags=re.DOTALL
        )
        if ld_match:
            try:
                ld = json.loads(ld_match.group(1))
                if isinstance(ld, dict):
                    upc = ld.get("gtin13") or ld.get("gtin14") or ld.get("gtin12")
                    brand_field = ld.get("brand")
                    if isinstance(brand_field, dict):
                        brand = brand_field.get("name")
                    elif isinstance(brand_field, str):
                        brand = brand_field
                    if isinstance(ld.get("image"), str):
                        image = ld.get("image")
            except json.JSONDecodeError:
                pass
        return ProductDetails(
            title=title,
            url=url,
            upc=upc,
            brand=brand,
            image_url=image,
            attributes={"tcin": tcin} if tcin else {},
        )

    def _parse_products(self, html: str) -> list[DealResult]:
        deals: list[DealResult] = []
        tree = HTMLParser(html)
        cards = tree.css("[data-test='@web/site-top-of-funnel/ProductCardWrapper']") or tree.css(
            "[data-test='product-card']"
        )
        for card in cards:
            title_el = card.css_first("[data-test='product-title']")
            price_el = card.css_first("[data-test='current-price']") or card.css_first(
                "[data-test*='price']"
            )
            was_el = card.css_first("[data-test='regular-price']") or card.css_first(
                ".h-text-grayDark"
            )
            link_el = card.css_first("a")
            if not (title_el and price_el and was_el and link_el):
                continue
            try:
                current = float(re.sub(r"[^\d.]", "", price_el.text()))
                original = float(re.sub(r"[^\d.]", "", was_el.text()))
            except ValueError:
                continue
            if original <= current:
                continue
            url = link_el.attributes.get("href") or ""
            if url.startswith("/"):
                url = f"https://www.target.com{url}"
            image_el = card.css_first("img")
            image = image_el.attributes.get("src") if image_el else None
            deals.append(
                DealResult(
                    title=title_el.text(strip=True),
                    retailer=self.retailer,
                    retailer_url=url,
                    original_price=original,
                    clearance_price=current,
                    image_url=image,
                )
            )
        return deals

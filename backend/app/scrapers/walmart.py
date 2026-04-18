from __future__ import annotations

import json
import re

from selectolax.parser import HTMLParser

from app.logging_config import get_logger
from app.scrapers.base import DealResult, ProductDetails, RetailerScraper

log = get_logger("scrapers.walmart")

CLEARANCE_URLS = [
    "https://www.walmart.com/shop/deals/flash-deals",
    "https://www.walmart.com/shop/deals/rollbacks",
    "https://www.walmart.com/cp/clearance/1070964",
]


class WalmartScraper(RetailerScraper):
    retailer = "walmart"

    async def scrape_clearance(self, categories: list[str] | None = None) -> list[DealResult]:
        deals: list[DealResult] = []
        for url in CLEARANCE_URLS:
            try:
                resp = await self.fetch(url)
            except Exception as exc:  # pragma: no cover - network errors
                log.warning("walmart_fetch_failed", url=url, error=str(exc))
                continue
            deals.extend(self._parse_listing(resp.text))
        log.info("walmart_scrape_complete", count=len(deals))
        return deals

    async def check_stock(self, url: str) -> bool:
        try:
            resp = await self.fetch(url)
        except Exception as exc:
            log.warning("walmart_stock_check_failed", url=url, error=str(exc))
            return False
        return "Out of stock" not in resp.text and "currently unavailable" not in resp.text.lower()

    async def get_product_details(self, url: str) -> ProductDetails:
        resp = await self.fetch(url)
        tree = HTMLParser(resp.text)
        title = self._text(tree, "h1")
        ld = self._extract_ldjson(resp.text)
        upc = ld.get("gtin13") or ld.get("gtin14") or ld.get("gtin12")
        image = ld.get("image") if isinstance(ld.get("image"), str) else None
        brand_field = ld.get("brand") or {}
        brand = brand_field.get("name") if isinstance(brand_field, dict) else brand_field
        return ProductDetails(
            title=title or "",
            url=url,
            upc=upc,
            brand=brand,
            image_url=image,
        )

    # -- parsing helpers ------------------------------------------------------

    def _parse_listing(self, html: str) -> list[DealResult]:
        deals: list[DealResult] = []
        tree = HTMLParser(html)
        # Walmart ships a large __NEXT_DATA__ JSON blob with structured items.
        next_data = self._extract_next_data(html)
        items = self._walk_items(next_data) if next_data else []
        for item in items:
            try:
                deal = self._item_to_deal(item)
                if deal:
                    deals.append(deal)
            except Exception as exc:  # pragma: no cover
                log.debug("walmart_item_parse_failed", error=str(exc))
        if deals:
            return deals

        # Fallback to DOM-based parsing if no structured data was found.
        for card in tree.css("[data-testid='list-view']"):
            try:
                deal = self._card_to_deal(card)
                if deal:
                    deals.append(deal)
            except Exception as exc:  # pragma: no cover
                log.debug("walmart_card_parse_failed", error=str(exc))
        return deals

    def _extract_next_data(self, html: str) -> dict | None:
        match = re.search(
            r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, flags=re.DOTALL
        )
        if not match:
            return None
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            return None

    def _extract_ldjson(self, html: str) -> dict:
        matches = re.findall(
            r'<script type="application/ld\+json">(.*?)</script>', html, flags=re.DOTALL
        )
        for raw in matches:
            try:
                data = json.loads(raw)
            except json.JSONDecodeError:
                continue
            if isinstance(data, dict) and data.get("@type") == "Product":
                return data
        return {}

    def _walk_items(self, blob: dict) -> list[dict]:
        # Walmart's JSON has item lists nested under different keys based on the
        # page. Recursively look for any list of dicts that look like products.
        results: list[dict] = []

        def walk(node):
            if isinstance(node, dict):
                if "usItemId" in node and "name" in node:
                    results.append(node)
                for v in node.values():
                    walk(v)
            elif isinstance(node, list):
                for v in node:
                    walk(v)

        walk(blob)
        return results

    def _item_to_deal(self, item: dict) -> DealResult | None:
        title = item.get("name")
        price_info = item.get("priceInfo", {}) or {}
        current = price_info.get("currentPrice", {}) or {}
        was = price_info.get("wasPrice", {}) or {}
        current_price = current.get("price") if isinstance(current, dict) else None
        original = was.get("price") if isinstance(was, dict) else None
        if not title or not current_price or not original or original <= current_price:
            return None
        url = item.get("canonicalUrl") or f"https://www.walmart.com/ip/{item.get('usItemId')}"
        if url.startswith("/"):
            url = f"https://www.walmart.com{url}"
        upc = item.get("upc") or (item.get("productAttributes") or {}).get("gtin")
        image = (item.get("imageInfo") or {}).get("thumbnailUrl")
        brand = item.get("brand")
        return DealResult(
            title=title,
            retailer=self.retailer,
            retailer_url=url,
            original_price=float(original),
            clearance_price=float(current_price),
            upc=upc,
            brand=brand,
            image_url=image,
            in_stock=item.get("availabilityStatusDisplayValue", "").lower()
            in ("", "in_stock", "in stock", "in-stock"),
        )

    def _card_to_deal(self, card) -> DealResult | None:
        title_el = card.css_first("[data-automation-id='product-title']")
        price_el = card.css_first("[data-automation-id='product-price']")
        was_el = card.css_first("[data-automation-id='strikethrough']")
        link_el = card.css_first("a")
        if not title_el or not price_el or not was_el or not link_el:
            return None
        try:
            current = float(re.sub(r"[^\d.]", "", price_el.text()))
            original = float(re.sub(r"[^\d.]", "", was_el.text()))
        except ValueError:
            return None
        url = link_el.attributes.get("href") or ""
        if url.startswith("/"):
            url = f"https://www.walmart.com{url}"
        return DealResult(
            title=title_el.text(strip=True),
            retailer=self.retailer,
            retailer_url=url,
            original_price=original,
            clearance_price=current,
        )

    def _text(self, tree: HTMLParser, selector: str) -> str | None:
        node = tree.css_first(selector)
        return node.text(strip=True) if node else None

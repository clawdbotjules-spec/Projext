from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any

from app.config import settings
from app.logging_config import get_logger

log = get_logger("analysis.keepa")


@dataclass
class KeepaProduct:
    asin: str
    title: str
    current_price: float | None
    avg_price_30d: float | None
    avg_price_90d: float | None
    lowest_price_90d: float | None
    sales_rank: int | None
    sales_rank_avg_30d: int | None
    seller_count: int | None
    buy_box_price: float | None
    buy_box_is_fba: bool | None
    brand: str | None
    category: str | None
    weight_g: float | None
    dimensions_mm: dict | None
    is_amazon_selling: bool
    raw: dict[str, Any]


class KeepaClient:
    """Thin wrapper around the ``keepa`` package.

    Keepa uses a token bucket: each product query consumes one token. Tokens
    regenerate continuously based on the user's plan. This client exposes a
    ``wait_for_tokens`` helper that blocks until enough tokens are available.
    """

    def __init__(self, api_key: str | None = None) -> None:
        self.api_key = api_key or settings.keepa_api_key
        self._api = None

    def _ensure_client(self):  # pragma: no cover - requires API key
        if not self.api_key:
            raise RuntimeError("KEEPA_API_KEY is not configured")
        if self._api is None:
            import keepa

            self._api = keepa.Keepa(self.api_key)
        return self._api

    def wait_for_tokens(self, required: int = 1, max_wait: float = 120.0) -> None:
        """Block until at least ``required`` tokens are available."""
        api = self._ensure_client()
        start = time.time()
        while True:
            status = api.update_status()
            tokens_left = status.get("tokensLeft") or 0
            if tokens_left >= required:
                return
            if time.time() - start > max_wait:
                raise TimeoutError("Timed out waiting for Keepa tokens")
            regen_rate_per_min = status.get("refillRate") or 5
            wait_s = max(5.0, (required - tokens_left) / (regen_rate_per_min / 60.0))
            log.info("keepa_waiting_for_tokens", tokens_left=tokens_left, wait_s=wait_s)
            time.sleep(min(wait_s, 30.0))

    def lookup_by_upc(self, upc: str) -> KeepaProduct | None:
        api = self._ensure_client()
        self.wait_for_tokens()
        try:
            products = api.query(upc, product_code_is_asin=False, stats=90)
        except Exception as exc:  # pragma: no cover
            log.warning("keepa_query_failed", upc=upc, error=str(exc))
            return None
        if not products:
            return None
        return self._to_dataclass(products[0])

    def lookup_by_asin(self, asin: str) -> KeepaProduct | None:
        api = self._ensure_client()
        self.wait_for_tokens()
        try:
            products = api.query(asin, stats=90)
        except Exception as exc:  # pragma: no cover
            log.warning("keepa_query_failed", asin=asin, error=str(exc))
            return None
        if not products:
            return None
        return self._to_dataclass(products[0])

    def _to_dataclass(self, p: dict[str, Any]) -> KeepaProduct:
        stats = p.get("stats") or {}
        # Keepa prices are in cents; -1 means "not available".
        def _price(value: float | int | None) -> float | None:
            if value is None or value < 0:
                return None
            return round(float(value) / 100.0, 2)

        def _rank(value: int | None) -> int | None:
            if value is None or value < 0:
                return None
            return int(value)

        offers = p.get("offers") or []
        seller_count = len(offers) if offers else stats.get("totalOfferCount")
        buy_box = stats.get("buyBoxPrice") if stats else None
        is_amazon = any(o.get("sellerId") == "ATVPDKIKX0DER" for o in offers)
        return KeepaProduct(
            asin=p.get("asin", ""),
            title=p.get("title", ""),
            current_price=_price((stats.get("current") or [None])[0] if stats else None),
            avg_price_30d=_price((stats.get("avg30") or [None])[0] if stats else None),
            avg_price_90d=_price((stats.get("avg90") or [None])[0] if stats else None),
            lowest_price_90d=_price((stats.get("min") or [[None, None]])[0][1] if stats else None),
            sales_rank=_rank((stats.get("current") or [None, None, None])[3] if stats else None),
            sales_rank_avg_30d=_rank(
                (stats.get("avg30") or [None, None, None])[3] if stats else None
            ),
            seller_count=seller_count,
            buy_box_price=_price(buy_box) if isinstance(buy_box, (int, float)) else None,
            buy_box_is_fba=stats.get("buyBoxIsFBA") if stats else None,
            brand=p.get("brand"),
            category=(p.get("categoryTree") or [{}])[-1].get("name"),
            weight_g=p.get("packageWeight") or None,
            dimensions_mm={
                "length": p.get("packageLength"),
                "width": p.get("packageWidth"),
                "height": p.get("packageHeight"),
            },
            is_amazon_selling=is_amazon,
            raw=p,
        )

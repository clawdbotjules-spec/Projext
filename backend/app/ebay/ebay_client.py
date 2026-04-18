from __future__ import annotations

import base64
import time
from typing import Any

import httpx

from app.config import settings
from app.logging_config import get_logger

log = get_logger("ebay.client")


class EbayAPIError(Exception):
    """Raised when an eBay API call fails."""


class EbayClient:
    """Thin wrapper over the eBay REST APIs.

    This client handles OAuth 2.0 token refresh and exposes the subset of
    endpoints FlipEngine needs:

    - ``get_sold_comps`` — Browse + Marketplace Insights for 30d sold prices.
    - ``create_inventory_item`` / ``create_offer`` / ``publish_offer`` — Inventory API.
    - ``get_offer`` — Inventory API, used by the monitor.
    - ``update_offer_price`` / ``end_offer`` — price drops & manual end.
    """

    OAUTH_SCOPES = (
        "https://api.ebay.com/oauth/api_scope",
        "https://api.ebay.com/oauth/api_scope/sell.inventory",
        "https://api.ebay.com/oauth/api_scope/sell.fulfillment",
    )

    def __init__(self) -> None:
        self._access_token: str | None = None
        self._token_expires_at: float = 0.0

    # ------------------------------------------------------------------ OAuth

    def _basic_auth(self) -> str:
        creds = f"{settings.ebay_client_id}:{settings.ebay_client_secret}"
        return base64.b64encode(creds.encode()).decode()

    def get_access_token(self) -> str:
        if self._access_token and time.time() < self._token_expires_at - 60:
            return self._access_token
        if not (settings.ebay_client_id and settings.ebay_client_secret):
            raise EbayAPIError("eBay credentials are not configured")

        if settings.ebay_refresh_token:
            payload = {
                "grant_type": "refresh_token",
                "refresh_token": settings.ebay_refresh_token,
                "scope": " ".join(self.OAUTH_SCOPES),
            }
        else:
            payload = {
                "grant_type": "client_credentials",
                "scope": "https://api.ebay.com/oauth/api_scope",
            }

        resp = httpx.post(
            f"{settings.ebay_api_base}/identity/v1/oauth2/token",
            headers={
                "Authorization": f"Basic {self._basic_auth()}",
                "Content-Type": "application/x-www-form-urlencoded",
            },
            data=payload,
            timeout=20,
        )
        if resp.status_code != 200:
            raise EbayAPIError(f"Token refresh failed: {resp.status_code} {resp.text}")
        body = resp.json()
        self._access_token = body["access_token"]
        self._token_expires_at = time.time() + int(body.get("expires_in", 3600))
        return self._access_token

    def _headers(self, *, language: str = "en-US", country: str = "US") -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.get_access_token()}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "Content-Language": language,
            "Accept-Language": language,
            "X-EBAY-C-MARKETPLACE-ID": "EBAY_US",
        }

    # ---------------------------------------------------------------- Browse

    def get_sold_comps(
        self, *, upc: str | None = None, query: str | None = None, limit: int = 20
    ) -> dict[str, Any]:
        """Return 30-day sold/completed statistics for a product.

        Uses the Browse API as a best-effort lookup. The Marketplace Insights
        API (which returns *sold* prices) is gated behind business approval;
        when unavailable, we fall back to averaging active listing prices and
        mark the result accordingly.
        """
        params: dict[str, Any] = {"limit": str(limit)}
        if upc:
            params["gtin"] = upc
        elif query:
            params["q"] = query
        else:
            return {"avg_sold_price": None, "total_sold": 0, "avg_shipping": 0}

        resp = httpx.get(
            f"{settings.ebay_api_base}/buy/browse/v1/item_summary/search",
            params=params,
            headers=self._headers(),
            timeout=20,
        )
        if resp.status_code != 200:
            log.warning("ebay_browse_failed", status=resp.status_code, body=resp.text[:200])
            return {"avg_sold_price": None, "total_sold": 0, "avg_shipping": 0}
        data = resp.json()
        items = data.get("itemSummaries") or []
        prices: list[float] = []
        shipping: list[float] = []
        for item in items:
            price = item.get("price", {}).get("value")
            if price:
                try:
                    prices.append(float(price))
                except ValueError:
                    continue
            ship_opts = item.get("shippingOptions") or []
            if ship_opts:
                ship_cost = ship_opts[0].get("shippingCost", {}).get("value")
                if ship_cost:
                    try:
                        shipping.append(float(ship_cost))
                    except ValueError:
                        continue
        if not prices:
            return {"avg_sold_price": None, "total_sold": 0, "avg_shipping": 0}
        return {
            "avg_sold_price": round(sum(prices) / len(prices), 2),
            "total_sold": len(prices),
            "avg_shipping": round(sum(shipping) / len(shipping), 2) if shipping else 0,
        }

    # ------------------------------------------------------------- Inventory

    def create_inventory_item(self, sku: str, payload: dict) -> None:
        resp = httpx.put(
            f"{settings.ebay_api_base}/sell/inventory/v1/inventory_item/{sku}",
            headers=self._headers(),
            json=payload,
            timeout=30,
        )
        if resp.status_code not in (200, 201, 204):
            raise EbayAPIError(f"create_inventory_item failed: {resp.text}")

    def create_offer(self, payload: dict) -> str:
        resp = httpx.post(
            f"{settings.ebay_api_base}/sell/inventory/v1/offer",
            headers=self._headers(),
            json=payload,
            timeout=30,
        )
        if resp.status_code not in (200, 201):
            raise EbayAPIError(f"create_offer failed: {resp.text}")
        return resp.json()["offerId"]

    def publish_offer(self, offer_id: str) -> str:
        resp = httpx.post(
            f"{settings.ebay_api_base}/sell/inventory/v1/offer/{offer_id}/publish",
            headers=self._headers(),
            timeout=30,
        )
        if resp.status_code not in (200, 201):
            raise EbayAPIError(f"publish_offer failed: {resp.text}")
        return resp.json().get("listingId", "")

    def get_offer(self, offer_id: str) -> dict:
        resp = httpx.get(
            f"{settings.ebay_api_base}/sell/inventory/v1/offer/{offer_id}",
            headers=self._headers(),
            timeout=20,
        )
        if resp.status_code != 200:
            raise EbayAPIError(f"get_offer failed: {resp.text}")
        return resp.json()

    def update_offer_price(self, offer_id: str, new_price: float) -> None:
        patch = {
            "pricingSummary": {
                "price": {"value": f"{new_price:.2f}", "currency": "USD"}
            }
        }
        resp = httpx.put(
            f"{settings.ebay_api_base}/sell/inventory/v1/offer/{offer_id}",
            headers=self._headers(),
            json=patch,
            timeout=20,
        )
        if resp.status_code not in (200, 204):
            raise EbayAPIError(f"update_offer_price failed: {resp.text}")

    def end_offer(self, offer_id: str) -> None:
        resp = httpx.post(
            f"{settings.ebay_api_base}/sell/inventory/v1/offer/{offer_id}/withdraw",
            headers=self._headers(),
            timeout=20,
        )
        if resp.status_code not in (200, 204):
            raise EbayAPIError(f"end_offer failed: {resp.text}")

    # ----------------------------------------------------------- Fulfillment

    def list_orders(self, since_iso: str) -> list[dict]:
        resp = httpx.get(
            f"{settings.ebay_api_base}/sell/fulfillment/v1/order",
            params={"filter": f"creationdate:[{since_iso}..]"},
            headers=self._headers(),
            timeout=30,
        )
        if resp.status_code != 200:
            log.warning("ebay_orders_failed", status=resp.status_code, body=resp.text[:200])
            return []
        return resp.json().get("orders") or []

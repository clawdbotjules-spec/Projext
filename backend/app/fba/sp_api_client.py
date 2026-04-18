from __future__ import annotations

import time
from typing import Any

import httpx

from app.config import settings
from app.logging_config import get_logger

log = get_logger("fba.sp_api")


class SPAPIError(Exception):
    pass


class SPAPIClient:
    """Minimal wrapper around Amazon's Selling Partner API.

    Implements LWA token exchange and just the endpoints FlipEngine depends on:
    eligibility preview and inbound plan creation. Full FBA automation (shipping
    labels, carton assignment, ARNs) requires more surface area than is sensible
    to build here — the planner generates a prep checklist and leaves the
    shipment submission step to the user.
    """

    LWA_TOKEN_URL = "https://api.amazon.com/auth/o2/token"
    API_BASE = "https://sellingpartnerapi-na.amazon.com"

    def __init__(self) -> None:
        self._access_token: str | None = None
        self._token_expires_at: float = 0.0

    def _get_access_token(self) -> str:
        if self._access_token and time.time() < self._token_expires_at - 60:
            return self._access_token
        if not all(
            [
                settings.amazon_sp_api_refresh_token,
                settings.amazon_sp_api_client_id,
                settings.amazon_sp_api_client_secret,
            ]
        ):
            raise SPAPIError("Amazon SP-API credentials are not configured")
        resp = httpx.post(
            self.LWA_TOKEN_URL,
            data={
                "grant_type": "refresh_token",
                "refresh_token": settings.amazon_sp_api_refresh_token,
                "client_id": settings.amazon_sp_api_client_id,
                "client_secret": settings.amazon_sp_api_client_secret,
            },
            timeout=20,
        )
        if resp.status_code != 200:
            raise SPAPIError(f"LWA token exchange failed: {resp.text}")
        body = resp.json()
        self._access_token = body["access_token"]
        self._token_expires_at = time.time() + int(body.get("expires_in", 3600))
        return self._access_token

    def _headers(self) -> dict[str, str]:
        return {
            "x-amz-access-token": self._get_access_token(),
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    def get_item_eligibility(
        self, asin: str, program: str = "INBOUND"
    ) -> dict[str, Any]:
        """``GET /fba/inbound/v1/eligibility/itemPreview``.

        Returns ``{"asin": ..., "eligible": bool, "reasons": [...]}``.
        """
        resp = httpx.get(
            f"{self.API_BASE}/fba/inbound/v1/eligibility/itemPreview",
            params={
                "asin": asin,
                "program": program,
                "marketplaceIds": settings.amazon_marketplace_id,
            },
            headers=self._headers(),
            timeout=30,
        )
        if resp.status_code != 200:
            raise SPAPIError(f"eligibility lookup failed: {resp.status_code} {resp.text}")
        payload = resp.json().get("payload", {})
        return {
            "asin": asin,
            "eligible": payload.get("isEligibleForProgram", False),
            "reasons": payload.get("ineligibilityReasonList") or [],
        }

    def create_inbound_plan(self, items: list[dict]) -> dict:
        """``POST /fba/inbound/2024-03-20/inboundPlans``. Returns the plan metadata."""
        resp = httpx.post(
            f"{self.API_BASE}/fba/inbound/2024-03-20/inboundPlans",
            headers=self._headers(),
            json={
                "marketplaceIds": [settings.amazon_marketplace_id],
                "sellerId": settings.amazon_seller_id,
                "items": items,
            },
            timeout=60,
        )
        if resp.status_code not in (200, 202):
            raise SPAPIError(f"inbound plan failed: {resp.text}")
        return resp.json()

from __future__ import annotations

from app.fba.sp_api_client import SPAPIClient, SPAPIError
from app.logging_config import get_logger

log = get_logger("fba.eligibility")


def check_asin_eligibility(asin: str) -> dict:
    """Return eligibility info for an ASIN in the user's selling account."""
    try:
        client = SPAPIClient()
        return client.get_item_eligibility(asin)
    except SPAPIError as exc:
        log.warning("eligibility_check_failed", asin=asin, error=str(exc))
        return {"asin": asin, "eligible": None, "reasons": [str(exc)]}

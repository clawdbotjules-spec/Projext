from __future__ import annotations

from fastapi import APIRouter, Body, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings as app_settings
from app.database import get_db
from app.models.settings import Setting

router = APIRouter()

DEFAULT_SETTINGS: dict = {
    "min_roi_threshold": app_settings.default_min_roi,
    "min_profit_per_unit": app_settings.default_min_profit,
    "max_sales_rank": app_settings.default_max_sales_rank,
    "ebay_sell_window_days": app_settings.default_ebay_sell_window_days,
    "auto_price_drop_day": app_settings.default_auto_price_drop_day,
    "price_drop_percentage": app_settings.default_price_drop_percentage,
    "enabled_retailers": ["walmart", "target", "home_depot", "cvs", "walgreens"],
    "telegram_enabled": True,
}


@router.get("")
def list_settings(db: Session = Depends(get_db)) -> dict:
    rows = db.execute(select(Setting)).scalars().all()
    db_values = {s.key: s.value for s in rows}
    merged = {**DEFAULT_SETTINGS, **db_values}
    return merged


@router.put("/{key}")
def update_setting(key: str, value: dict | list | str | int | float | bool | None = Body(...), db: Session = Depends(get_db)) -> dict:
    setting = db.get(Setting, key)
    if setting:
        setting.value = value
    else:
        setting = Setting(key=key, value=value)
        db.add(setting)
    db.commit()
    return {"key": key, "value": value}


@router.post("/test-keepa")
def test_keepa() -> dict:
    if not app_settings.keepa_api_key:
        raise HTTPException(status_code=400, detail="KEEPA_API_KEY not configured")
    try:
        import keepa

        api = keepa.Keepa(app_settings.keepa_api_key)
        status = api.update_status()
        return {"status": "ok", "tokens_left": status.get("tokensLeft")}
    except Exception as e:  # pragma: no cover
        raise HTTPException(status_code=502, detail=f"Keepa error: {e}") from e


@router.post("/test-ebay")
def test_ebay() -> dict:
    from app.ebay.ebay_client import EbayClient

    if not app_settings.ebay_client_id or not app_settings.ebay_client_secret:
        raise HTTPException(status_code=400, detail="eBay credentials not configured")
    client = EbayClient()
    try:
        token = client.get_access_token()
        return {"status": "ok", "token_prefix": token[:10] + "..."}
    except Exception as e:  # pragma: no cover
        raise HTTPException(status_code=502, detail=f"eBay error: {e}") from e


@router.post("/test-telegram")
def test_telegram() -> dict:
    from app.notifications.telegram_bot import send_message

    if not app_settings.telegram_bot_token or not app_settings.telegram_chat_id:
        raise HTTPException(status_code=400, detail="Telegram credentials not configured")
    send_message("✅ FlipEngine test message — configuration looks good!")
    return {"status": "sent"}

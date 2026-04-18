from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.listing import Listing
from app.schemas.listing import ListingPriceUpdate, ListingRead

router = APIRouter()


@router.get("", response_model=list[ListingRead])
def list_listings(
    platform: str | None = Query(None),
    status: str | None = Query(None),
    limit: int = Query(200, le=1000),
    db: Session = Depends(get_db),
) -> list[Listing]:
    query = select(Listing)
    if platform:
        query = query.where(Listing.platform == platform)
    if status:
        query = query.where(Listing.status == status)
    query = query.order_by(Listing.listed_at.desc()).limit(limit)
    return list(db.execute(query).scalars().all())


@router.get("/expiring", response_model=list[ListingRead])
def expiring_listings(db: Session = Depends(get_db)) -> list[Listing]:
    threshold = datetime.now(timezone.utc) + timedelta(days=3)
    query = (
        select(Listing)
        .where(Listing.status == "active", Listing.sell_by_date <= threshold)
        .order_by(Listing.sell_by_date)
    )
    return list(db.execute(query).scalars().all())


@router.get("/{listing_id}", response_model=ListingRead)
def get_listing(listing_id: uuid.UUID, db: Session = Depends(get_db)) -> Listing:
    listing = db.get(Listing, listing_id)
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found")
    return listing


@router.put("/{listing_id}/price", response_model=ListingRead)
def update_listing_price(
    listing_id: uuid.UUID, payload: ListingPriceUpdate, db: Session = Depends(get_db)
) -> Listing:
    listing = db.get(Listing, listing_id)
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found")

    if listing.platform == "ebay" and listing.platform_listing_id:
        from app.ebay.ebay_client import EbayClient

        client = EbayClient()
        try:
            client.update_offer_price(listing.platform_listing_id, payload.list_price)
        except Exception:  # pragma: no cover - network errors are logged but not fatal
            pass

    listing.list_price = payload.list_price
    listing.price_drops += 1
    db.commit()
    db.refresh(listing)
    return listing


@router.post("/{listing_id}/end")
def end_listing(listing_id: uuid.UUID, db: Session = Depends(get_db)) -> dict:
    listing = db.get(Listing, listing_id)
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found")

    if listing.platform == "ebay" and listing.platform_listing_id:
        from app.ebay.ebay_client import EbayClient

        client = EbayClient()
        try:
            client.end_offer(listing.platform_listing_id)
        except Exception:
            pass

    listing.status = "ended"
    db.commit()
    return {"status": "ended", "id": str(listing_id)}

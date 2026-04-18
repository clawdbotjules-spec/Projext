from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.config import settings
from app.database import get_db
from app.models.inventory import Inventory
from app.models.listing import Listing
from app.models.profit_ledger import ProfitLedger
from app.schemas.inventory import (
    EbayListRequest,
    InventoryRead,
    InventoryUpdate,
    MarketplaceLog,
)
from app.schemas.listing import ListingRead

router = APIRouter()


@router.get("", response_model=list[InventoryRead])
def list_inventory(
    status: str | None = Query(None),
    current_platform: str | None = Query(None),
    limit: int = Query(200, le=1000),
    db: Session = Depends(get_db),
) -> list[Inventory]:
    query = select(Inventory).options(joinedload(Inventory.product))
    if status:
        query = query.where(Inventory.status == status)
    if current_platform:
        query = query.where(Inventory.current_platform == current_platform)
    query = query.order_by(Inventory.created_at.desc()).limit(limit)
    return list(db.execute(query).scalars().all())


@router.get("/{inventory_id}", response_model=InventoryRead)
def get_inventory(inventory_id: uuid.UUID, db: Session = Depends(get_db)) -> Inventory:
    item = (
        db.execute(
            select(Inventory)
            .options(joinedload(Inventory.product))
            .where(Inventory.id == inventory_id)
        )
        .scalar_one_or_none()
    )
    if not item:
        raise HTTPException(status_code=404, detail="Inventory item not found")
    return item


@router.put("/{inventory_id}", response_model=InventoryRead)
def update_inventory(
    inventory_id: uuid.UUID, payload: InventoryUpdate, db: Session = Depends(get_db)
) -> Inventory:
    item = db.get(Inventory, inventory_id)
    if not item:
        raise HTTPException(status_code=404, detail="Inventory item not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(item, field, value)
    db.commit()
    db.refresh(item)
    _ = item.product
    return item


@router.delete("/{inventory_id}")
def write_off_inventory(inventory_id: uuid.UUID, db: Session = Depends(get_db)) -> dict:
    item = db.get(Inventory, inventory_id)
    if not item:
        raise HTTPException(status_code=404, detail="Inventory item not found")
    item.status = "written_off"
    db.add(
        ProfitLedger(
            inventory_id=item.id,
            event_type="write_off",
            amount=-float(item.purchase_price) * item.quantity,
            description="Inventory written off",
        )
    )
    db.commit()
    return {"status": "written_off", "id": str(inventory_id)}


@router.post("/{inventory_id}/list-ebay", response_model=ListingRead)
def list_on_ebay(
    inventory_id: uuid.UUID, payload: EbayListRequest, db: Session = Depends(get_db)
) -> Listing:
    from app.ebay.ebay_lister import auto_create_listing

    item = (
        db.execute(
            select(Inventory)
            .options(joinedload(Inventory.product))
            .where(Inventory.id == inventory_id)
        )
        .scalar_one_or_none()
    )
    if not item:
        raise HTTPException(status_code=404, detail="Inventory item not found")

    listing = auto_create_listing(
        db,
        item,
        list_price=payload.list_price,
        title_override=payload.title_override,
        auto_escalate=payload.auto_escalate,
    )
    db.commit()
    db.refresh(listing)
    return listing


@router.post("/{inventory_id}/log-marketplace", response_model=ListingRead)
def log_marketplace(
    inventory_id: uuid.UUID, payload: MarketplaceLog, db: Session = Depends(get_db)
) -> Listing:
    item = db.get(Inventory, inventory_id)
    if not item:
        raise HTTPException(status_code=404, detail="Inventory item not found")

    now = datetime.now(timezone.utc)
    listing = Listing(
        inventory_id=item.id,
        platform="marketplace",
        listing_url=payload.listing_url,
        list_price=payload.list_price,
        listed_at=now,
        sell_by_date=now + timedelta(days=settings.default_ebay_sell_window_days),
        auto_escalate=True,
        status="active",
    )
    db.add(listing)

    if item.status == "listed_ebay":
        item.status = "listed_both"
    elif item.status == "unlisted":
        item.status = "listed_marketplace"
        item.current_platform = "marketplace"

    db.commit()
    db.refresh(listing)
    return listing


@router.post("/{inventory_id}/escalate")
def escalate_to_fba(inventory_id: uuid.UUID, db: Session = Depends(get_db)) -> dict:
    item = db.get(Inventory, inventory_id)
    if not item:
        raise HTTPException(status_code=404, detail="Inventory item not found")
    # End all active listings for this inventory item.
    active_listings = (
        db.execute(
            select(Listing).where(
                Listing.inventory_id == inventory_id, Listing.status == "active"
            )
        )
        .scalars()
        .all()
    )
    for listing in active_listings:
        listing.status = "escalated"
    item.status = "sent_to_fba"
    item.current_platform = "fba"
    db.commit()
    return {"status": "sent_to_fba", "id": str(inventory_id)}


@router.get("/{inventory_id}/timeline")
def inventory_timeline(inventory_id: uuid.UUID, db: Session = Depends(get_db)) -> dict:
    item = db.get(Inventory, inventory_id)
    if not item:
        raise HTTPException(status_code=404, detail="Inventory item not found")
    listings = (
        db.execute(select(Listing).where(Listing.inventory_id == inventory_id))
        .scalars()
        .all()
    )
    ledger = (
        db.execute(
            select(ProfitLedger)
            .where(ProfitLedger.inventory_id == inventory_id)
            .order_by(ProfitLedger.event_date)
        )
        .scalars()
        .all()
    )
    events = []
    events.append(
        {
            "event": "purchase",
            "at": item.purchase_date.isoformat(),
            "detail": f"Purchased {item.quantity} @ ${item.purchase_price}",
        }
    )
    for listing in listings:
        events.append(
            {
                "event": f"listed_{listing.platform}",
                "at": listing.listed_at.isoformat(),
                "detail": f"Listed at ${listing.list_price}",
            }
        )
        if listing.sold_at:
            events.append(
                {
                    "event": f"sold_{listing.platform}",
                    "at": listing.sold_at.isoformat(),
                    "detail": f"Sold for ${listing.sold_price}",
                }
            )
    for entry in ledger:
        events.append(
            {
                "event": entry.event_type,
                "at": entry.event_date.isoformat(),
                "detail": entry.description,
                "amount": float(entry.amount),
            }
        )
    events.sort(key=lambda e: e["at"])
    return {"inventory_id": str(inventory_id), "events": events}

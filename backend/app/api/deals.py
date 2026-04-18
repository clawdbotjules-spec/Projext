from __future__ import annotations

import uuid
from datetime import date

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models.inventory import Inventory
from app.models.product import Product
from app.models.sourcing_deal import SourcingDeal
from app.schemas.deal import DealPurchase, DealRead
from app.schemas.inventory import InventoryRead

router = APIRouter()


@router.get("", response_model=list[DealRead])
def list_deals(
    status: str | None = Query(None),
    retailer: str | None = Query(None),
    min_discount: float | None = Query(None),
    limit: int = Query(100, le=500),
    db: Session = Depends(get_db),
) -> list[SourcingDeal]:
    query = select(SourcingDeal).options(joinedload(SourcingDeal.product))
    if status:
        query = query.where(SourcingDeal.status == status)
    if retailer:
        query = query.where(SourcingDeal.retailer == retailer)
    if min_discount is not None:
        query = query.where(SourcingDeal.discount_pct >= min_discount)
    query = query.order_by(SourcingDeal.found_at.desc()).limit(limit)
    return list(db.execute(query).scalars().all())


@router.get("/{deal_id}", response_model=DealRead)
def get_deal(deal_id: uuid.UUID, db: Session = Depends(get_db)) -> SourcingDeal:
    deal = (
        db.execute(
            select(SourcingDeal)
            .options(joinedload(SourcingDeal.product))
            .where(SourcingDeal.id == deal_id)
        )
        .scalar_one_or_none()
    )
    if not deal:
        raise HTTPException(status_code=404, detail="Deal not found")
    return deal


@router.post("/{deal_id}/purchase", response_model=InventoryRead)
def purchase_deal(
    deal_id: uuid.UUID, payload: DealPurchase, db: Session = Depends(get_db)
) -> Inventory:
    deal = db.get(SourcingDeal, deal_id)
    if not deal:
        raise HTTPException(status_code=404, detail="Deal not found")

    price_paid = payload.actual_price_paid or float(deal.clearance_price)
    inventory = Inventory(
        product_id=deal.product_id,
        sourcing_deal_id=deal.id,
        quantity=payload.quantity,
        purchase_price=price_paid,
        purchase_date=payload.purchase_date or date.today(),
        purchase_retailer=payload.purchase_retailer or deal.retailer,
        receipt_image_url=payload.receipt_image_url,
        notes=payload.notes,
        status="unlisted",
    )
    deal.status = "purchased"
    db.add(inventory)
    db.commit()
    db.refresh(inventory)

    # Record purchase in profit ledger.
    from app.models.profit_ledger import ProfitLedger

    db.add(
        ProfitLedger(
            inventory_id=inventory.id,
            event_type="purchase",
            amount=-(price_paid * payload.quantity),
            platform=deal.retailer,
            description=f"Purchased {payload.quantity} × {deal.product.title}",
        )
    )
    db.commit()
    db.refresh(inventory)
    # Eagerly load product so response serialization is complete.
    _ = inventory.product
    return inventory


@router.post("/{deal_id}/skip")
def skip_deal(deal_id: uuid.UUID, db: Session = Depends(get_db)) -> dict:
    deal = db.get(SourcingDeal, deal_id)
    if not deal:
        raise HTTPException(status_code=404, detail="Deal not found")
    deal.status = "skipped"
    db.commit()
    return {"status": "skipped", "id": str(deal.id)}


@router.post("/scan")
def trigger_scan(
    retailer: str = Query(..., description="walmart|target|home_depot|cvs|walgreens"),
    background: BackgroundTasks = BackgroundTasks(),
) -> dict:
    # Enqueue a Celery scraping task. The task is defined in app.tasks.scraping.
    from app.tasks.scraping import scrape_retailer

    task = scrape_retailer.delay(retailer)
    return {"status": "queued", "retailer": retailer, "task_id": task.id}

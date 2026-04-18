from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.fba.fba_planner import build_shipment, prep_checklist
from app.models.fba_shipment import FBAShipment
from app.models.inventory import Inventory
from app.schemas.fba import (
    FBAShipmentCreate,
    FBAShipmentRead,
    FBAShipmentUpdate,
    PrepChecklistItem,
)

router = APIRouter()


@router.get("/shipments", response_model=list[FBAShipmentRead])
def list_shipments(db: Session = Depends(get_db)) -> list[FBAShipment]:
    return list(
        db.execute(select(FBAShipment).order_by(FBAShipment.created_at.desc()))
        .scalars()
        .all()
    )


@router.post("/shipments", response_model=FBAShipmentRead)
def create_shipment(payload: FBAShipmentCreate, db: Session = Depends(get_db)) -> FBAShipment:
    items = (
        db.execute(
            select(Inventory)
            .options(joinedload(Inventory.product))
            .where(Inventory.id.in_(payload.inventory_ids))
        )
        .scalars()
        .all()
    )
    if not items:
        raise HTTPException(status_code=400, detail="No inventory items found for shipment")

    shipment = build_shipment(db, items, name=payload.shipment_name)
    db.commit()
    db.refresh(shipment)
    return shipment


@router.get("/shipments/{shipment_id}", response_model=FBAShipmentRead)
def get_shipment(shipment_id: uuid.UUID, db: Session = Depends(get_db)) -> FBAShipment:
    shipment = db.get(FBAShipment, shipment_id)
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")
    return shipment


@router.get("/shipments/{shipment_id}/checklist", response_model=list[PrepChecklistItem])
def get_prep_checklist(
    shipment_id: uuid.UUID, db: Session = Depends(get_db)
) -> list[PrepChecklistItem]:
    shipment = db.get(FBAShipment, shipment_id)
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")
    return prep_checklist(db, shipment)


@router.put("/shipments/{shipment_id}", response_model=FBAShipmentRead)
def update_shipment(
    shipment_id: uuid.UUID, payload: FBAShipmentUpdate, db: Session = Depends(get_db)
) -> FBAShipment:
    shipment = db.get(FBAShipment, shipment_id)
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(shipment, field, value)
    db.commit()
    db.refresh(shipment)
    return shipment


@router.get("/eligibility/{asin}")
def check_eligibility(asin: str) -> dict:
    from app.fba.eligibility import check_asin_eligibility

    return check_asin_eligibility(asin)

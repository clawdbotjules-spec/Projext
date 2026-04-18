from __future__ import annotations

from collections.abc import Iterable

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.analysis.profit_calculator import _fba_size_tier, calculate_fba_profit
from app.fba.eligibility import check_asin_eligibility
from app.logging_config import get_logger
from app.models.fba_shipment import FBAShipment
from app.models.inventory import Inventory
from app.models.price_analysis import PriceAnalysis
from app.schemas.fba import PrepChecklistItem

log = get_logger("fba.planner")


def build_shipment(
    db: Session, inventory_items: Iterable[Inventory], name: str | None = None
) -> FBAShipment:
    """Create an ``FBAShipment`` grouping ``inventory_items``.

    The planner estimates per-unit profit using the latest ``PriceAnalysis`` row
    for each product and flags gated items before creating the shipment.
    """
    items_payload = []
    total_units = 0
    total_profit = 0.0

    for inv in inventory_items:
        analysis = db.execute(
            select(PriceAnalysis)
            .where(PriceAnalysis.product_id == inv.product_id)
            .order_by(PriceAnalysis.analysis_date.desc())
            .limit(1)
        ).scalar_one_or_none()

        buy_box = float(analysis.amazon_buy_box_price) if analysis and analysis.amazon_buy_box_price else None
        per_unit_profit = 0.0
        if buy_box:
            result = calculate_fba_profit(
                buy_box_price=buy_box,
                purchase_price=float(inv.purchase_price),
                weight_oz=float(inv.product.weight_oz) if inv.product.weight_oz else None,
                dimensions=inv.product.dimensions_inches,
            )
            per_unit_profit = result.profit

        eligibility = None
        if inv.product.asin:
            eligibility = check_asin_eligibility(inv.product.asin)

        items_payload.append(
            {
                "inventory_id": str(inv.id),
                "asin": inv.product.asin,
                "title": inv.product.title,
                "quantity": inv.quantity,
                "purchase_price": float(inv.purchase_price),
                "buy_box_price": buy_box,
                "estimated_profit_per_unit": round(per_unit_profit, 2),
                "size_tier": _fba_size_tier(
                    float(inv.product.weight_oz) if inv.product.weight_oz else None,
                    inv.product.dimensions_inches,
                ),
                "eligibility": eligibility,
            }
        )
        total_units += inv.quantity
        total_profit += per_unit_profit * inv.quantity
        inv.status = "sent_to_fba"
        inv.current_platform = "fba"

    shipment = FBAShipment(
        shipment_name=name or f"Shipment {len(items_payload)} items",
        items=items_payload,
        total_units=total_units,
        estimated_profit=round(total_profit, 2),
        status="planned",
    )
    db.add(shipment)
    return shipment


def prep_checklist(db: Session, shipment: FBAShipment) -> list[PrepChecklistItem]:
    """Build a prep checklist for a shipment.

    Prep requirements are heuristic: liquids get poly-bagged, small items get
    suffocation stickers, fragile categories get bubble-wrap.
    """
    checklist: list[PrepChecklistItem] = []
    for item in shipment.items or []:
        inventory = db.get(Inventory, item["inventory_id"])
        requirements: list[str] = ["Cover existing barcode with FNSKU label"]
        title_lower = (inventory.product.title if inventory else item["title"]).lower()
        category = (inventory.product.category if inventory else "") or ""
        if any(k in title_lower for k in ("liquid", "shampoo", "lotion", "oil")):
            requirements.append("Poly-bag + leak-protection seal")
        if any(k in title_lower for k in ("glass", "ceramic", "figurine")):
            requirements.append("Bubble-wrap (min 2 layers)")
        if item.get("size_tier") == "small_standard":
            requirements.append("Apply suffocation warning (poly-bag ≥15\" opening)")
        if "apparel" in category.lower() or "clothing" in category.lower():
            requirements.append("Poly-bag with suffocation warning")
        checklist.append(
            PrepChecklistItem(
                inventory_id=item["inventory_id"],
                title=item["title"],
                asin=item.get("asin"),
                fnsku=None,  # populated after SP-API createInboundPlan
                quantity=item["quantity"],
                prep_requirements=requirements,
                label_type="FNSKU",
            )
        )
    return checklist

"""initial schema

Revision ID: 20260418_0001
Revises:
Create Date: 2026-04-18
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql


revision = "20260418_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "products",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("upc", sa.String(14), nullable=True),
        sa.Column("ean", sa.String(13), nullable=True),
        sa.Column("asin", sa.String(10), nullable=True),
        sa.Column("title", sa.Text, nullable=False),
        sa.Column("brand", sa.String(255), nullable=True),
        sa.Column("category", sa.String(255), nullable=True),
        sa.Column("image_url", sa.Text, nullable=True),
        sa.Column("weight_oz", sa.Numeric(10, 2), nullable=True),
        sa.Column("dimensions_inches", postgresql.JSONB, nullable=True),
        sa.Column("is_amazon_gated", sa.Boolean, server_default=sa.text("false"), nullable=False),
        sa.Column("amazon_category", sa.String(255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_products_upc", "products", ["upc"], unique=True)
    op.create_index("ix_products_asin", "products", ["asin"])

    op.create_table(
        "sourcing_deals",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("product_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("products.id", ondelete="CASCADE"), nullable=False),
        sa.Column("retailer", sa.String(50), nullable=False),
        sa.Column("retailer_url", sa.Text, nullable=False),
        sa.Column("original_price", sa.Numeric(10, 2), nullable=False),
        sa.Column("clearance_price", sa.Numeric(10, 2), nullable=False),
        sa.Column("discount_pct", sa.Numeric(5, 2), nullable=False),
        sa.Column("in_stock", sa.Boolean, server_default=sa.text("true"), nullable=False),
        sa.Column("store_location", sa.String(255), nullable=True),
        sa.Column("found_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", sa.String(20), server_default="new", nullable=False),
    )
    op.create_index("ix_sourcing_deals_retailer_status", "sourcing_deals", ["retailer", "status"])
    op.create_index("ix_sourcing_deals_found_at", "sourcing_deals", ["found_at"])

    op.create_table(
        "inventory",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("product_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("products.id", ondelete="CASCADE"), nullable=False),
        sa.Column("sourcing_deal_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("sourcing_deals.id", ondelete="SET NULL"), nullable=True),
        sa.Column("quantity", sa.Integer, nullable=False),
        sa.Column("purchase_price", sa.Numeric(10, 2), nullable=False),
        sa.Column("purchase_date", sa.Date, nullable=False),
        sa.Column("purchase_retailer", sa.String(50), nullable=True),
        sa.Column("receipt_image_url", sa.Text, nullable=True),
        sa.Column("condition", sa.String(20), server_default="new", nullable=False),
        sa.Column("status", sa.String(30), server_default="unlisted", nullable=False),
        sa.Column("current_platform", sa.String(20), nullable=True),
        sa.Column("notes", sa.Text, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_inventory_status", "inventory", ["status"])
    op.create_index("ix_inventory_current_platform", "inventory", ["current_platform"])

    op.create_table(
        "listings",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("inventory_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("inventory.id", ondelete="CASCADE"), nullable=False),
        sa.Column("platform", sa.String(20), nullable=False),
        sa.Column("platform_listing_id", sa.String(100), nullable=True),
        sa.Column("listing_url", sa.Text, nullable=True),
        sa.Column("list_price", sa.Numeric(10, 2), nullable=False),
        sa.Column("listed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("sell_by_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("auto_escalate", sa.Boolean, server_default=sa.text("true"), nullable=False),
        sa.Column("status", sa.String(20), server_default="active", nullable=False),
        sa.Column("views", sa.Integer, server_default="0", nullable=False),
        sa.Column("watchers", sa.Integer, server_default="0", nullable=False),
        sa.Column("price_drops", sa.Integer, server_default="0", nullable=False),
        sa.Column("sold_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("sold_price", sa.Numeric(10, 2), nullable=True),
        sa.Column("platform_fees", sa.Numeric(10, 2), nullable=True),
        sa.Column("shipping_cost", sa.Numeric(10, 2), nullable=True),
        sa.Column("net_profit", sa.Numeric(10, 2), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_listings_platform_status", "listings", ["platform", "status"])
    op.create_index("ix_listings_sell_by_date", "listings", ["sell_by_date"])

    op.create_table(
        "price_analysis",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("product_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("products.id", ondelete="CASCADE"), nullable=False),
        sa.Column("analysis_date", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("amazon_current_price", sa.Numeric(10, 2), nullable=True),
        sa.Column("amazon_avg_price_30d", sa.Numeric(10, 2), nullable=True),
        sa.Column("amazon_avg_price_90d", sa.Numeric(10, 2), nullable=True),
        sa.Column("amazon_lowest_price_90d", sa.Numeric(10, 2), nullable=True),
        sa.Column("amazon_sales_rank", sa.Integer, nullable=True),
        sa.Column("amazon_sales_rank_avg_30d", sa.Integer, nullable=True),
        sa.Column("amazon_seller_count", sa.Integer, nullable=True),
        sa.Column("amazon_buy_box_price", sa.Numeric(10, 2), nullable=True),
        sa.Column("amazon_is_buy_box_fba", sa.Boolean, nullable=True),
        sa.Column("amazon_fba_fees", sa.Numeric(10, 2), nullable=True),
        sa.Column("amazon_estimated_profit", sa.Numeric(10, 2), nullable=True),
        sa.Column("amazon_estimated_roi", sa.Numeric(5, 2), nullable=True),
        sa.Column("ebay_avg_sold_price_30d", sa.Numeric(10, 2), nullable=True),
        sa.Column("ebay_total_sold_30d", sa.Integer, nullable=True),
        sa.Column("ebay_avg_shipping", sa.Numeric(10, 2), nullable=True),
        sa.Column("ebay_estimated_fees", sa.Numeric(10, 2), nullable=True),
        sa.Column("ebay_estimated_profit", sa.Numeric(10, 2), nullable=True),
        sa.Column("ebay_estimated_roi", sa.Numeric(5, 2), nullable=True),
        sa.Column("recommended_platform", sa.String(20), nullable=True),
        sa.Column("confidence_score", sa.Numeric(3, 2), nullable=True),
        sa.Column("reasoning", sa.Text, nullable=True),
    )

    op.create_table(
        "fba_shipments",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("shipment_name", sa.String(255), nullable=True),
        sa.Column("status", sa.String(20), server_default="planned", nullable=False),
        sa.Column("items", postgresql.JSONB, nullable=True),
        sa.Column("total_units", sa.Integer, nullable=True),
        sa.Column("estimated_profit", sa.Numeric(10, 2), nullable=True),
        sa.Column("shipping_cost", sa.Numeric(10, 2), nullable=True),
        sa.Column("tracking_number", sa.String(100), nullable=True),
        sa.Column("shipped_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "profit_ledger",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("inventory_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("inventory.id", ondelete="SET NULL"), nullable=True),
        sa.Column("event_type", sa.String(30), nullable=False),
        sa.Column("amount", sa.Numeric(10, 2), nullable=False),
        sa.Column("platform", sa.String(20), nullable=True),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("event_date", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_ledger_inventory_event", "profit_ledger", ["inventory_id", "event_type"])
    op.create_index("ix_ledger_event_date", "profit_ledger", ["event_date"])

    op.create_table(
        "settings",
        sa.Column("key", sa.String(100), primary_key=True),
        sa.Column("value", postgresql.JSONB, nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("settings")
    op.drop_index("ix_ledger_event_date", table_name="profit_ledger")
    op.drop_index("ix_ledger_inventory_event", table_name="profit_ledger")
    op.drop_table("profit_ledger")
    op.drop_table("fba_shipments")
    op.drop_table("price_analysis")
    op.drop_index("ix_listings_sell_by_date", table_name="listings")
    op.drop_index("ix_listings_platform_status", table_name="listings")
    op.drop_table("listings")
    op.drop_index("ix_inventory_current_platform", table_name="inventory")
    op.drop_index("ix_inventory_status", table_name="inventory")
    op.drop_table("inventory")
    op.drop_index("ix_sourcing_deals_found_at", table_name="sourcing_deals")
    op.drop_index("ix_sourcing_deals_retailer_status", table_name="sourcing_deals")
    op.drop_table("sourcing_deals")
    op.drop_index("ix_products_asin", table_name="products")
    op.drop_index("ix_products_upc", table_name="products")
    op.drop_table("products")

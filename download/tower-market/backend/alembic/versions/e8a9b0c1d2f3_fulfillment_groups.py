"""گره انجام سفارش (فروشگاه برج)، توافق نسخه‌دار، گروه‌های اجرا و زنجیرهٔ نگهداری — نسخهٔ ۱٫۱۳

Revision ID: e8a9b0c1d2f3
Revises: d7f6a1b2c3d4
"""
import sqlalchemy as sa
from alembic import op

revision = "e8a9b0c1d2f3"
down_revision = "d7f6a1b2c3d4"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("orders", sa.Column("node_fee_total_rials", sa.BigInteger(), nullable=False,
                                      server_default="0"))

    op.create_table(
        "fulfillment_nodes",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("market_id", sa.Integer(), sa.ForeignKey("markets.id"), nullable=False, index=True),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("location_text", sa.String(200), nullable=True),
        sa.Column("open_hours", sa.JSON(), nullable=True),
        sa.Column("max_daily_parcels", sa.Integer(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("created_by_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "node_operators",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("node_id", sa.Integer(), sa.ForeignKey("fulfillment_nodes.id"), nullable=False, index=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False, index=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("granted_by_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("node_id", "user_id", name="uq_node_operator"),
    )
    op.create_table(
        "node_capabilities",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("node_id", sa.Integer(), sa.ForeignKey("fulfillment_nodes.id"), nullable=False, index=True),
        sa.Column("service", sa.String(30), nullable=False, index=True),
        sa.Column("category_id", sa.Integer(), sa.ForeignKey("categories.id"), nullable=True, index=True),
        sa.Column("allowed", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("capacity_limit", sa.Integer(), nullable=True),
        sa.Column("fee_payer", sa.String(10), nullable=False, server_default="seller"),
        sa.Column("fee_mode", sa.String(10), nullable=False, server_default="fixed"),
        sa.Column("fee_amount_rials", sa.BigInteger(), nullable=False, server_default="0"),
        sa.Column("fee_percent", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("fee_cap_rials", sa.BigInteger(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.UniqueConstraint("node_id", "service", "category_id", name="uq_node_service_category"),
    )
    op.create_table(
        "seller_node_agreement_versions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("market_id", sa.Integer(), nullable=False, index=True),
        sa.Column("seller_profile_id", sa.Integer(), sa.ForeignKey("seller_profiles.id"), nullable=False, index=True),
        sa.Column("node_id", sa.Integer(), sa.ForeignKey("fulfillment_nodes.id"), nullable=False, index=True),
        sa.Column("version_no", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="active", index=True),
        sa.Column("terms", sa.JSON(), nullable=False),
        sa.Column("accepted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("accepted_by_id", sa.Integer(), nullable=True),
        sa.Column("terminated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("terminate_reason", sa.Text(), nullable=True),
        sa.Column("terminate_by_id", sa.Integer(), nullable=True),
        sa.Column("created_by_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("seller_profile_id", "node_id", "version_no", name="uq_agreement_version"),
    )
    op.create_table(
        "fulfillment_groups",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("seller_order_id", sa.Integer(), sa.ForeignKey("seller_orders.id"), nullable=False, index=True),
        sa.Column("market_id", sa.Integer(), nullable=False, index=True),
        sa.Column("node_id", sa.Integer(), sa.ForeignKey("fulfillment_nodes.id"), nullable=True, index=True),
        sa.Column("service", sa.String(30), nullable=False),
        sa.Column("seq", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("status", sa.String(20), nullable=False, server_default="pending", index=True),
        sa.Column("fee_rials", sa.BigInteger(), nullable=False, server_default="0"),
        sa.Column("fee_payer", sa.String(10), nullable=True),
        sa.Column("fee_breakdown", sa.JSON(), nullable=True),
        sa.Column("fee_entry_id", sa.Integer(), nullable=True),
        sa.Column("pickup_code", sa.String(10), nullable=True),
        sa.Column("due_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("ready_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("delivered_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("delivered_by_id", sa.Integer(), nullable=True),
        sa.Column("cancelled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("cancel_reason", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "fulfillment_items",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("group_id", sa.Integer(), sa.ForeignKey("fulfillment_groups.id"), nullable=False, index=True),
        sa.Column("order_item_id", sa.Integer(), sa.ForeignKey("order_items.id"), nullable=False, index=True),
        sa.Column("qty", sa.Integer(), nullable=False),
        sa.UniqueConstraint("order_item_id", name="uq_fulfillment_item"),
    )
    op.create_table(
        "stock_movements",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("market_id", sa.Integer(), nullable=False, index=True),
        sa.Column("offer_id", sa.Integer(), sa.ForeignKey("offers.id"), nullable=False, index=True),
        sa.Column("owner_seller_profile_id", sa.Integer(), sa.ForeignKey("seller_profiles.id"), nullable=False, index=True),
        sa.Column("node_id", sa.Integer(), sa.ForeignKey("fulfillment_nodes.id"), nullable=False, index=True),
        sa.Column("type", sa.String(20), nullable=False, server_default="send_to_node"),
        sa.Column("qty", sa.Integer(), nullable=False),
        sa.Column("qty_confirmed", sa.Integer(), nullable=True),
        sa.Column("shortage_qty", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("status", sa.String(20), nullable=False, server_default="in_transit", index=True),
        sa.Column("batch_ref", sa.String(120), nullable=True),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("sent_by_id", sa.Integer(), nullable=True),
        sa.Column("received_by_id", sa.Integer(), nullable=True),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "custody_positions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("market_id", sa.Integer(), nullable=False, index=True),
        sa.Column("node_id", sa.Integer(), sa.ForeignKey("fulfillment_nodes.id"), nullable=False, index=True),
        sa.Column("owner_seller_profile_id", sa.Integer(), sa.ForeignKey("seller_profiles.id"), nullable=False, index=True),
        sa.Column("offer_id", sa.Integer(), sa.ForeignKey("offers.id"), nullable=False, index=True),
        sa.Column("qty", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("quarantined_qty", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("node_id", "owner_seller_profile_id", "offer_id", name="uq_custody_position"),
    )
    op.create_table(
        "custody_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("market_id", sa.Integer(), nullable=False, index=True),
        sa.Column("node_id", sa.Integer(), sa.ForeignKey("fulfillment_nodes.id"), nullable=False, index=True),
        sa.Column("owner_seller_profile_id", sa.Integer(), nullable=False, index=True),
        sa.Column("offer_id", sa.Integer(), nullable=False, index=True),
        sa.Column("event_type", sa.String(30), nullable=False),
        sa.Column("qty", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("position_qty_after", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("ref_movement_id", sa.Integer(), nullable=True),
        sa.Column("ref_group_id", sa.Integer(), nullable=True),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("actor_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("custody_events")
    op.drop_table("custody_positions")
    op.drop_table("stock_movements")
    op.drop_table("fulfillment_items")
    op.drop_table("fulfillment_groups")
    op.drop_table("seller_node_agreement_versions")
    op.drop_table("node_capabilities")
    op.drop_table("node_operators")
    op.drop_table("fulfillment_nodes")
    op.drop_column("orders", "node_fee_total_rials")

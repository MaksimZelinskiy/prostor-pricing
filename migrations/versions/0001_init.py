from alembic import op
import sqlalchemy as sa

revision = "0001_init"
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    op.create_table(
        "products",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("sku", sa.String(64), nullable=False, unique=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("base_price", sa.Numeric(12, 2), nullable=False),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default=sa.text("true")),
    )
    op.create_index("ix_products_sku_active", "products", ["sku", "is_active"])

    op.create_table(
        "stores",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("code", sa.String(32), nullable=False, unique=True),
        sa.Column("name", sa.String(255), nullable=False),
    )
    op.create_index("ix_stores_code", "stores", ["code"])  # по желанию

    op.create_table(
        "promotions",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("starts_at", sa.DateTime, nullable=False),
        sa.Column("ends_at", sa.DateTime, nullable=False),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default=sa.text("true")),
        sa.Column("priority", sa.Integer, nullable=False, server_default="0"),
    )
    op.create_index("ix_promotions_active_window_prio", "promotions", ["is_active", "starts_at", "ends_at", "priority"])

    op.create_table(
        "promotion_rules",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("promotion_id", sa.Integer, sa.ForeignKey("promotions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("type", sa.String(16), nullable=False),
        sa.Column("value", sa.Numeric(12, 2), nullable=False),
        sa.Column("selector", sa.JSON, nullable=False, server_default=sa.text("'{}'::json")),
    )
    op.create_check_constraint("ck_promotion_rules_type", "promotion_rules", "type IN ('percent', 'fixed', 'bundle')")
    op.create_index("ix_promotion_rules_promotion_id", "promotion_rules", ["promotion_id"])


def downgrade():
    op.drop_index("ix_promotion_rules_promotion_id", table_name="promotion_rules")
    op.drop_table("promotion_rules")
    op.drop_index("ix_promotions_active_window_prio", table_name="promotions")
    op.drop_table("promotions")
    op.drop_index("ix_stores_code", table_name="stores")
    op.drop_table("stores")
    op.drop_index("ix_products_sku_active", table_name="products")
    op.drop_table("products")
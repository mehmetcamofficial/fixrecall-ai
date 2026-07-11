"""Add Memory Engine timeline metadata and retrieval indexes."""

from alembic import op

revision = "0002_memory_engine"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE memories ADD COLUMN IF NOT EXISTS metadata JSONB NOT NULL DEFAULT '{}'")
    op.execute("ALTER TABLE memories ADD COLUMN IF NOT EXISTS importance_score DECIMAL(5,4) NOT NULL DEFAULT 0.5000")
    op.execute("ALTER TABLE memories ADD COLUMN IF NOT EXISTS occurred_at TIMESTAMPTZ NOT NULL DEFAULT now()")
    op.execute("ALTER TABLE memories ALTER COLUMN confidence SET DEFAULT 0.5000")
    op.execute("UPDATE memories SET confidence = 0.5000 WHERE confidence IS NULL")
    op.execute("ALTER TABLE memories ALTER COLUMN confidence SET NOT NULL")
    op.execute("CREATE INDEX IF NOT EXISTS ix_memories_asset_timeline ON memories (asset_id, occurred_at)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_memories_user_created ON memories (user_id, created_at)")


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_memories_user_created")
    op.execute("DROP INDEX IF EXISTS ix_memories_asset_timeline")
    op.execute("ALTER TABLE memories ALTER COLUMN confidence DROP NOT NULL")
    op.execute("ALTER TABLE memories DROP COLUMN IF EXISTS occurred_at")
    op.execute("ALTER TABLE memories DROP COLUMN IF EXISTS importance_score")
    op.execute("ALTER TABLE memories DROP COLUMN IF EXISTS metadata")

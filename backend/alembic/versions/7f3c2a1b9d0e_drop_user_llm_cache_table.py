"""drop user_llm_cache table

Revision ID: 7f3c2a1b9d0e
Revises: 0554bcfc2af7
Create Date: 2026-11-24 16:45:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "7f3c2a1b9d0e"
down_revision: str | Sequence[str] | None = "0554bcfc2af7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Drop legacy Postgres LLM cache table (replaced by Redis-only caching)."""
    op.drop_index("idx_user_prompt", table_name="user_llm_cache")
    op.drop_table("user_llm_cache")


def downgrade() -> None:
    """Recreate legacy Postgres LLM cache table."""
    op.create_table(
        "user_llm_cache",
        sa.Column("idx", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("llm", sa.String(), nullable=False),
        sa.Column("prompt", sa.Text(), nullable=False),
        sa.Column("response", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["user.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("idx", "user_id", "llm", "prompt"),
    )
    op.create_index(
        "idx_user_prompt", "user_llm_cache", ["user_id", "prompt"], unique=False
    )

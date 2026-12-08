"""add durable PDF ingestion jobs

Revision ID: c51d7a2b94ef
Revises: b3a94ce0195f
Create Date: 2026-12-08 20:40:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c51d7a2b94ef"
down_revision: Union[str, Sequence[str], None] = "b3a94ce0195f"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("book", sa.Column("file_path", sa.String(), nullable=True))
    op.execute("ALTER TYPE book_upload_status ADD VALUE IF NOT EXISTS 'DELETING'")
    op.create_table(
        "ingestion_job",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("book_id", sa.Integer(), nullable=False),
        sa.Column(
            "status",
            sa.String(length=32),
            server_default="QUEUED",
            nullable=False,
        ),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["book_id"], ["book.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_ingestion_job_book_id"), "ingestion_job", ["book_id"], unique=False
    )
    op.create_index(
        op.f("ix_ingestion_job_status"), "ingestion_job", ["status"], unique=False
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_ingestion_job_status"), table_name="ingestion_job")
    op.drop_index(op.f("ix_ingestion_job_book_id"), table_name="ingestion_job")
    op.drop_table("ingestion_job")
    op.drop_column("book", "file_path")

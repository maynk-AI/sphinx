"""add repository sync status

Revision ID: 60ab20c6e43d
Revises: 68942bbb9577
Create Date: 2026-12-24 13:54:12.556805
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "60ab20c6e43d"
down_revision: Union[str, Sequence[str], None] = "68942bbb9577"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "repositories",
        sa.Column(
            "sync_status",
            sa.String(length=20),
            server_default="pending",
            nullable=False,
        ),
    )

    op.add_column(
        "repositories",
        sa.Column("sync_error", sa.Text(), nullable=True),
    )

    op.execute("""
        UPDATE repositories
        SET sync_status = 'completed'
        WHERE last_synced_at IS NOT NULL
    """)


def downgrade() -> None:
    op.drop_column("repositories", "sync_error")
    op.drop_column("repositories", "sync_status")
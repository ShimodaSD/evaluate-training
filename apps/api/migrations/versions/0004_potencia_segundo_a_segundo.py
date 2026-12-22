"""segundos em cada watt por atividade

Revision ID: 5d8e2f7a1b94
Revises: 3f1a9c2b7d40
Create Date: 2026-12-22 02:30:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "5d8e2f7a1b94"
down_revision: str | Sequence[str] | None = "3f1a9c2b7d40"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("activities", sa.Column("power_seconds", sa.JSON(), nullable=True))


def downgrade() -> None:
    op.drop_column("activities", "power_seconds")

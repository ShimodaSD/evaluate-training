"""FC por potência, melhores trechos e perfil do atleta

Revision ID: 8c4b1e6f3a27
Revises: 5d8e2f7a1b94
Create Date: 2026-12-22 03:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "8c4b1e6f3a27"
down_revision: str | Sequence[str] | None = "5d8e2f7a1b94"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("activities", sa.Column("hr_power_blocks", sa.JSON(), nullable=True))
    op.add_column("activities", sa.Column("best_efforts", sa.JSON(), nullable=True))
    op.create_table(
        "athlete_profile",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("z2_min_w", sa.Integer(), nullable=True),
        sa.Column("z2_max_w", sa.Integer(), nullable=True),
        sa.Column("hr_max", sa.Integer(), nullable=True),
        sa.Column("race_distance_m", sa.Integer(), nullable=True),
        sa.Column("race_date", sa.Date(), nullable=True),
        sa.Column("race_goal_s", sa.Integer(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("athlete_profile")
    op.drop_column("activities", "best_efforts")
    op.drop_column("activities", "hr_power_blocks")

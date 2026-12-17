"""dados de saúde da garmin

Revision ID: 3b1f0d9a6c2e
Revises: 7c784e2845fe
Create Date: 2026-12-17 00:00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "3b1f0d9a6c2e"
down_revision: str | Sequence[str] | None = "7c784e2845fe"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "wellness_days",
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("resting_hr", sa.Integer(), nullable=True),
        sa.Column("hrv_last_night", sa.Integer(), nullable=True),
        sa.Column("hrv_status", sa.String(length=20), nullable=True),
        sa.Column("hrv_low", sa.Integer(), nullable=True),
        sa.Column("hrv_high", sa.Integer(), nullable=True),
        sa.Column("sleep_s", sa.Integer(), nullable=True),
        sa.Column("sleep_score", sa.Integer(), nullable=True),
        sa.Column("sleep_need_s", sa.Integer(), nullable=True),
        sa.Column("body_battery_max", sa.Integer(), nullable=True),
        sa.Column("stress_avg", sa.Integer(), nullable=True),
        sa.Column("steps", sa.Integer(), nullable=True),
        sa.Column("vo2max", sa.Float(), nullable=True),
        sa.Column("fetched_on", sa.Date(), nullable=False),
        sa.PrimaryKeyConstraint("date"),
    )


def downgrade() -> None:
    op.drop_table("wellness_days")

"""add humidity, dew point, and rainfall fields

Revision ID: a41c9e6d2b37
Revises: 3811a8c24ded
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "a41c9e6d2b37"
down_revision: str | Sequence[str] | None = "3811a8c24ded"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "weather_records_daily",
        sa.Column("relative_humidity_mean_d", sa.Float(), nullable=True),
    )
    op.add_column(
        "weather_records_daily",
        sa.Column("dew_point_mean_d", sa.Float(), nullable=True),
    )
    op.add_column(
        "weather_records_daily",
        sa.Column("rain_sum_d", sa.Float(), nullable=True),
    )
    op.add_column(
        "weather_records_hourly",
        sa.Column("relative_humidity_hourly", sa.Float(), nullable=True),
    )
    op.add_column(
        "weather_records_hourly",
        sa.Column("dew_point_hourly", sa.Float(), nullable=True),
    )
    op.add_column(
        "weather_records_hourly",
        sa.Column("rain_hourly", sa.Float(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("weather_records_hourly", "rain_hourly")
    op.drop_column("weather_records_hourly", "dew_point_hourly")
    op.drop_column("weather_records_hourly", "relative_humidity_hourly")
    op.drop_column("weather_records_daily", "rain_sum_d")
    op.drop_column("weather_records_daily", "dew_point_mean_d")
    op.drop_column("weather_records_daily", "relative_humidity_mean_d")

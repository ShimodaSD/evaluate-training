from __future__ import annotations

import datetime as dt

from sqlalchemy import Date, Integer
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class AthleteProfile(Base):
    """O que só o atleta sabe ou confirma. Uma linha só (id 1): o app tem um usuário."""

    __tablename__ = "athlete_profile"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    z2_min_w: Mapped[int | None] = mapped_column(Integer)
    z2_max_w: Mapped[int | None] = mapped_column(Integer)
    hr_max: Mapped[int | None] = mapped_column(Integer)
    race_distance_m: Mapped[int | None] = mapped_column(Integer)
    race_date: Mapped[dt.date | None] = mapped_column(Date)
    race_goal_s: Mapped[int | None] = mapped_column(Integer)

from __future__ import annotations

import datetime as dt

from sqlalchemy import Date, Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class WellnessRecord(Base):
    """Um dia de dados de saúde da Garmin. Dias sem registro ficam com tudo vazio."""

    __tablename__ = "wellness_days"

    date: Mapped[dt.date] = mapped_column(Date, primary_key=True)
    resting_hr: Mapped[int | None] = mapped_column(Integer)
    hrv_last_night: Mapped[int | None] = mapped_column(Integer)
    hrv_status: Mapped[str | None] = mapped_column(String(20))
    hrv_low: Mapped[int | None] = mapped_column(Integer)
    hrv_high: Mapped[int | None] = mapped_column(Integer)
    sleep_s: Mapped[int | None] = mapped_column(Integer)
    sleep_score: Mapped[int | None] = mapped_column(Integer)
    sleep_need_s: Mapped[int | None] = mapped_column(Integer)
    body_battery_max: Mapped[int | None] = mapped_column(Integer)
    stress_avg: Mapped[int | None] = mapped_column(Integer)
    steps: Mapped[int | None] = mapped_column(Integer)
    vo2max: Mapped[float | None] = mapped_column(Float)
    # Dia (no fuso do usuário) em que foi lido: lido no próprio dia ainda pode estar incompleto.
    fetched_on: Mapped[dt.date] = mapped_column(Date)

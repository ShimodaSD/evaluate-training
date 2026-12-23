from __future__ import annotations

import datetime as dt
from typing import Literal

from pydantic import BaseModel

SignalLevel = Literal["good", "warning", "critical"]
Readiness = Literal["ready", "easy", "recover"]


class WellnessDay(BaseModel):
    date: dt.date
    resting_hr: int | None = None
    hrv_last_night: int | None = None
    hrv_status: str | None = None
    sleep_s: int | None = None
    sleep_score: int | None = None
    sleep_need_s: int | None = None
    body_battery_max: int | None = None
    stress_avg: int | None = None
    steps: int | None = None
    # Bom/atenção/alerta de cada métrica do dia, pelas mesmas regras dos sinais.
    levels: dict[str, SignalLevel] = {}


class WellnessSignal(BaseModel):
    key: Literal["hrv", "resting_hr", "sleep", "body_battery", "stress"]
    level: SignalLevel
    message: str


class WellnessReport(BaseModel):
    date: dt.date
    readiness: Readiness | None
    signals: list[WellnessSignal]
    resting_hr_baseline: float | None
    hrv_range: tuple[int, int] | None
    vo2max: float | None
    vo2max_change: float | None
    days: list[WellnessDay]

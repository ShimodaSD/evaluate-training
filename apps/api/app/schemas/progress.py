"""Zonas estimadas e previsão de prova."""

from __future__ import annotations

import datetime as dt
from typing import Literal, Self

from pydantic import BaseModel, Field, model_validator

RaceDistance = Literal[5000, 10000, 21097, 42195]


class BikeZ2In(BaseModel):
    min_w: int = Field(gt=0, le=1000)
    max_w: int = Field(gt=0, le=1000)

    @model_validator(mode="after")
    def _ordered(self) -> Self:
        if self.min_w >= self.max_w:
            raise ValueError("o mínimo da Zona 2 precisa ser menor que o máximo")
        return self


class HrMaxIn(BaseModel):
    # None volta a usar a maior FC das atividades.
    hr_max: int | None = Field(ge=120, le=230)


class RaceIn(BaseModel):
    distance_m: RaceDistance
    date: dt.date
    goal_s: int | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def _plausible_goal(self) -> Self:
        if self.goal_s and not 140 <= self.goal_s / (self.distance_m / 1000) <= 900:
            raise ValueError("o tempo desejado não combina com a distância")
        return self


class HrMax(BaseModel):
    """FC máxima na corrida; na bike ela costuma ser menor."""

    run_bpm: int
    bike_bpm: int
    # None quando foi o atleta que informou.
    observed_on: dt.date | None


class BikeZ2Estimate(BaseModel):
    # needs_harder: nenhum trecho chegou perto do teto, e o app não extrapola.
    status: Literal["ready", "needs_harder", "needs_data", "noisy"]
    rides: int
    blocks: int
    top_bpm: int | None = None
    highest_bpm: int | None = None
    min_w: int | None = None
    max_w: int | None = None
    margin_w: int | None = None


class RunZones(BaseModel):
    easy_max_bpm: int
    hard_min_bpm: int
    margin_bpm: int


class MonthPower(BaseModel):
    month: dt.date
    watts: int
    blocks: int


class ZonesReport(BaseModel):
    hr_max: HrMax | None
    bike: BikeZ2Estimate | None
    bike_z2: tuple[int, int] | None
    run: RunZones | None
    # Watts na mesma FC, mês a mês: subir é evoluir.
    reference_bpm: int | None
    progress: list[MonthPower]


class RaceEffort(BaseModel):
    date: dt.date
    distance_m: int
    duration_s: float
    hr_pct: int | None
    # Forte = FC média perto ou acima do segundo limiar. Sem isso a previsão é só um piso.
    hard: bool


class RacePrediction(BaseModel):
    time_s: int
    margin_s: int
    effort: RaceEffort
    weekly_km: float


class RaceLimiter(BaseModel):
    kind: Literal["consistency", "base", "speed", "balanced"]
    gap_days: int | None = None
    fatigue_k: float | None = None


class RaceReport(BaseModel):
    race: RaceIn | None
    prediction: RacePrediction | None
    limiter: RaceLimiter | None

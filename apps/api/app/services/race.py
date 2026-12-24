"""Previsão do tempo de prova a partir dos melhores trechos corridos.

De onde vêm os números:
- Até a meia: Riegel, t2 = t1 x (d2/d1)^1,07. Com esse expoente a previsão saiu calibrada em 10 km
  e meia, mas otimista demais na maratona (Vickers e Vertosick 2016,
  https://pmc.ncbi.nlm.nih.gov/articles/PMC5000509/).
- Maratona: modelo 1 do mesmo estudo, que soma o volume semanal. Erro quadrático médio de
  227,6 min², ou cerca de 15 min.
- Margem até a meia: 95% dos 154 corredores de um estudo com relógio ficaram a ±299 s em 10 km e
  ±400 s na meia (https://www.frontiersin.org/articles/10.3389/fspor.2025.1517632/full).
  shortcut: o relógio usa outro método; trocar pelo erro do próprio atleta quando houver provas.
- Janela de 16 semanas de treino (https://pmc.ncbi.nlm.nih.gov/articles/PMC7664951/).
- Parar 7 a 13 dias custou cerca de 4% na maratona
  (https://pmc.ncbi.nlm.nih.gov/articles/PMC9871827/).
- Trecho forte: FC média a partir do segundo limiar menos um desvio, 93,5 - 3,4% da máxima
  (https://pmc.ncbi.nlm.nih.gov/articles/PMC11829848/).
"""

from __future__ import annotations

import datetime as dt
import math
from itertools import pairwise

from sqlalchemy.orm import Session, undefer

from app.models import Activity
from app.schemas.progress import (
    HrMax,
    RaceEffort,
    RaceIn,
    RaceLimiter,
    RacePrediction,
    RaceReport,
)
from app.services.activities import list_activities
from app.services.profile import get_profile
from app.services.zones import find_hr_max

RIEGEL_K = 1.07
# O estudo testou 1,06 e 1,08 como variações da média: fora disso o perfil pende para um lado.
K_SPEED, K_BASE = 1.06, 1.08
MARATHON_M = 42195
MARATHON_MIN_EFFORT_M = 5000
MARGIN_S = {5000: 142, 10000: 299, 21097: 400, MARATHON_M: 905}  # 5 km: a de 10 km por Riegel
WINDOW_WEEKS = 16
GAP_WEEKS = 12
GAP_DAYS = 7
HARD_HR = 0.90
MILE_M = 1609.344


def riegel(time_s: float, from_m: float, to_m: float) -> float:
    return time_s * (to_m / from_m) ** RIEGEL_K


def marathon_time(riegel_s: float, weekly_m: float) -> float:
    """Modelo 1 de Vickers e Vertosick: velocidades em m/s, volume em milhas por semana."""
    speed = 0.16018617 + 0.83076202 * MARATHON_M / riegel_s + 0.06423826 * (weekly_m / MILE_M / 10)
    return MARATHON_M / speed


def _efforts(runs: list[Activity], hr_max: HrMax | None) -> list[RaceEffort]:
    """O melhor tempo em cada distância."""
    best: dict[int, RaceEffort] = {}
    for run in runs:
        for distance, (seconds, bpm) in (run.best_efforts or {}).items():
            meters = int(distance)
            if meters in best and best[meters].duration_s <= seconds:
                continue
            pct = bpm / hr_max.run_bpm if bpm and hr_max else None
            best[meters] = RaceEffort(
                date=run.activity_date,
                distance_m=meters,
                duration_s=seconds,
                hr_pct=round(100 * pct) if pct else None,
                hard=pct is not None and pct >= HARD_HR,
            )
    return sorted(best.values(), key=lambda e: e.distance_m)


def _weekly_m(runs: list[Activity], today: dt.date) -> float:
    days = (today - runs[0].activity_date).days + 1
    return sum(r.distance_m for r in runs) / max(days / 7, 1)


def predict(efforts: list[RaceEffort], target_m: int, weekly_m: float) -> RacePrediction | None:
    if target_m == MARATHON_M:
        efforts = [e for e in efforts if e.distance_m >= MARATHON_MIN_EFFORT_M]
    if not efforts:
        return None
    hard = [e for e in efforts if e.hard]
    if hard:  # a distância mais parecida com a da prova
        effort = min(hard, key=lambda e: abs(math.log(target_m / e.distance_m)))
    else:  # nenhum foi até o limite: o mais rápido é o que menos subestima
        effort = min(efforts, key=lambda e: riegel(e.duration_s, e.distance_m, target_m))
    time_s = riegel(effort.duration_s, effort.distance_m, target_m)
    if target_m == MARATHON_M:
        time_s = marathon_time(time_s, weekly_m)
    return RacePrediction(
        time_s=round(time_s),
        margin_s=MARGIN_S[target_m],
        effort=effort,
        weekly_km=round(weekly_m / 1000, 1),
    )


def find_limiter(
    efforts: list[RaceEffort], run_days: list[dt.date], today: dt.date
) -> RaceLimiter | None:
    """O que mais segura o resultado: constância primeiro, depois resistência ou velocidade."""
    start = today - dt.timedelta(weeks=GAP_WEEKS)
    days = [max(d, start) for d in run_days] + [today + dt.timedelta(days=1)]
    gap = max(((b - a).days - 1 for a, b in pairwise(days)), default=0)
    if gap >= GAP_DAYS:
        return RaceLimiter(kind="consistency", gap_days=gap)
    hard = [e for e in efforts if e.hard]
    # Trechos do mesmo dia são a mesma corrida: não dizem como o ritmo cai com a distância.
    if len(hard) < 2 or hard[0].date == hard[-1].date:
        return None
    short, long = hard[0], hard[-1]
    k = math.log(long.duration_s / short.duration_s) / math.log(long.distance_m / short.distance_m)
    kind = "base" if k > K_BASE else "speed" if k < K_SPEED else "balanced"
    return RaceLimiter(kind=kind, fatigue_k=round(k, 2))


def build_race(db: Session, today: dt.date) -> RaceReport:
    profile = get_profile(db)
    if profile.race_distance_m is None:
        return RaceReport(race=None, prediction=None, limiter=None)
    race = RaceIn(
        distance_m=profile.race_distance_m, date=profile.race_date, goal_s=profile.race_goal_s
    )
    start = today - dt.timedelta(weeks=WINDOW_WEEKS)
    activities = list_activities(db, start, today, [undefer(Activity.best_efforts)])
    runs = [a for a in activities if a.sport == "run"]
    if not runs:
        return RaceReport(race=race, prediction=None, limiter=None)
    efforts = _efforts(runs, find_hr_max(db, today))
    return RaceReport(
        race=race,
        prediction=predict(efforts, race.distance_m, _weekly_m(runs, today)),
        limiter=find_limiter(efforts, [r.activity_date for r in runs], today),
    )

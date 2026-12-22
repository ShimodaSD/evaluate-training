"""Comparação entre o treino planejado e a atividade realizada.

Regras:
- Se a atividade tem uma volta (lap) por passo do treino (o padrão quando o
  treino estruturado é executado no relógio Garmin), cada passo é comparado
  com sua volta. Uma volta extra no final (relógio parado depois) é ignorada.
- Caso contrário, compara-se apenas o total; o alvo médio só é avaliado
  quando o treino tem um único passo de esforço (ex.: rodagem contínua).
- Volume: distância total ou, se algum passo de esforço é por tempo, duração total.
- Aderência (0 a 100) = média entre a nota de volume (1 - |realizado/planejado - 1|)
  e a fração de passos dentro do alvo.
- Volume cumprido, mas com alvos que não dá para conferir (sem uma volta por passo):
  a aderência fica vazia e o status é "unrated", para não aprovar um tiro trotado.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

from app.schemas.activity import Lap, Sport, pace_from
from app.schemas.comparison import PaceStatus, StepComparison, WorkoutComparison
from app.schemas.plan import PlannedStep, PlannedWorkoutStructure

PACE_TOLERANCE_S = 5
POWER_TOLERANCE_W = 5
# Em s/km: 3 s/100m na natação; no ciclismo 5 s/km ≈ 1,3 km/h a 30 km/h.
SPORT_TOLERANCE_S: dict[str, int] = {"swim": 30}
DONE_THRESHOLD_PCT = 80.0


class ActivityLike(Protocol):
    distance_m: float
    duration_s: float
    avg_power_w: float | None
    sport: Sport
    laps: Sequence[Lap]


def classify_pace(
    pace: float | None, low: float | None, high: float | None, tolerance: int = PACE_TOLERANCE_S
) -> PaceStatus | None:
    """Classifica o pace realizado em relação à faixa alvo (low = mais rápido)."""
    if pace is None or low is None:
        return None
    high = high if high is not None else low
    if pace < low - tolerance:
        return "fast"
    if pace > high + tolerance:
        return "slow"
    return "in_range"


def classify_power(power: float | None, low: float | None, high: float | None) -> PaceStatus | None:
    """Potência em relação à faixa alvo; "fast" é acima da faixa, "slow" abaixo."""
    if power is None or low is None:
        return None
    high = high if high is not None else low
    if power > high + POWER_TOLERANCE_W:
        return "fast"
    if power < low - POWER_TOLERANCE_W:
        return "slow"
    return "in_range"


def _target_status(
    step: PlannedStep, pace: float | None, power: float | None, tolerance: int
) -> PaceStatus | None:
    if step.is_rest:
        return None
    if step.power_min_w is not None:
        return classify_power(power, step.power_min_w, step.power_max_w)
    return classify_pace(pace, step.pace_min_s_per_km, step.pace_max_s_per_km, tolerance)


def _aligned_laps(steps: list[PlannedStep], laps: Sequence[Lap]) -> Sequence[Lap] | None:
    if len(steps) <= 1 or not laps:
        return None
    if len(laps) == len(steps):
        return laps
    if len(laps) == len(steps) + 1:
        return laps[: len(steps)]
    return None


def _compare_steps(
    steps: list[PlannedStep], laps: Sequence[Lap], tolerance: int
) -> list[StepComparison]:
    result = []
    for index, (step, lap) in enumerate(zip(steps, laps, strict=True)):
        pace = pace_from(lap.distance_m, lap.duration_s)
        result.append(
            StepComparison(
                index=index,
                name=step.name,
                intensity=step.intensity,
                is_rest=step.is_rest,
                planned_distance_m=step.distance_m,
                planned_duration_s=step.duration_s,
                target_pace_min_s_per_km=step.pace_min_s_per_km,
                target_pace_max_s_per_km=step.pace_max_s_per_km,
                target_power_min_w=step.power_min_w,
                target_power_max_w=step.power_max_w,
                actual_distance_m=lap.distance_m,
                actual_duration_s=lap.duration_s,
                actual_pace_s_per_km=pace,
                actual_avg_hr=lap.avg_hr,
                actual_avg_power_w=lap.avg_power_w,
                pace_status=_target_status(step, pace, lap.avg_power_w, tolerance),
            )
        )
    return result


def _duration_ratio(duration_s: float, planned: tuple[float, float] | None) -> float | None:
    """Realizado / planejado; 1 em qualquer ponto da faixa estimada."""
    if not planned or not planned[0]:
        return None
    return duration_s / min(max(duration_s, planned[0]), planned[1])


def compare_workout(plan: PlannedWorkoutStructure, activity: ActivityLike) -> WorkoutComparison:
    steps = plan.expanded_steps()
    planned_distance = plan.total_distance_m
    efforts = [s for s in steps if not s.is_rest]
    distance_ratio = duration_ratio = None
    if any(s.distance_m is None for s in efforts):
        duration_ratio = _duration_ratio(activity.duration_s, plan.estimated_duration_s)
    elif planned_distance:
        distance_ratio = activity.distance_m / planned_distance
    overall_pace = pace_from(activity.distance_m, activity.duration_s)
    tolerance = SPORT_TOLERANCE_S.get(activity.sport, PACE_TOLERANCE_S)

    step_comparisons: list[StepComparison] | None = None
    pace_status: PaceStatus | None = None
    pace_ratio: float | None = None

    laps = _aligned_laps(steps, activity.laps)
    if laps is not None:
        step_comparisons = _compare_steps(steps, laps, tolerance)
        evaluated = [s for s in step_comparisons if s.pace_status is not None]
        if evaluated:
            pace_ratio = sum(s.pace_status == "in_range" for s in evaluated) / len(evaluated)
    else:
        if len(efforts) == 1:
            pace_status = _target_status(efforts[0], overall_pace, activity.avg_power_w, tolerance)
            if pace_status is not None:
                pace_ratio = 1.0 if pace_status == "in_range" else 0.0

    volume_ratio = distance_ratio if distance_ratio is not None else duration_ratio
    volume = max(0.0, 1 - abs(volume_ratio - 1)) if volume_ratio is not None else None
    has_target = any(s.power_min_w is not None or s.pace_min_s_per_km is not None for s in efforts)
    scores = [s for s in (volume, pace_ratio) if s is not None]
    adherence = round(100 * sum(scores) / len(scores), 1) if scores else None
    if pace_ratio is None and has_target and (adherence or 0) >= DONE_THRESHOLD_PCT:
        adherence = None

    if adherence is None:
        status = "unrated"
    else:
        status = "done" if adherence >= DONE_THRESHOLD_PCT else "partial"

    return WorkoutComparison(
        planned_distance_m=planned_distance,
        actual_distance_m=activity.distance_m,
        distance_ratio=round(distance_ratio, 3) if distance_ratio is not None else None,
        duration_ratio=round(duration_ratio, 3) if duration_ratio is not None else None,
        planned_duration_s=plan.estimated_duration_s,
        actual_duration_s=activity.duration_s,
        actual_pace_s_per_km=overall_pace,
        pace_status=pace_status,
        pace_in_range_ratio=round(pace_ratio, 3) if pace_ratio is not None else None,
        steps=step_comparisons,
        adherence_pct=adherence,
        status=status,
    )

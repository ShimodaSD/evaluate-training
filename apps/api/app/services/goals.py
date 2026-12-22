"""Mede a semana pelo objetivo de cada esporte: Z2 na bike, base e tiros na corrida."""

from __future__ import annotations

from app.schemas.activity import ActivityOut, pace_from
from app.schemas.comparison import (
    BikeGoal,
    EasyRuns,
    HardRuns,
    PlannedVsDone,
    StepComparison,
    WeekGoals,
)
from app.schemas.plan import PlannedWorkoutStructure, RepeatBlock

# Trecho forte: alvo até 10% mais lento que o alvo mais rápido do treino.
HARD_MARGIN = 1.1
HARD_ZONE = 4


def is_hard_run(plan: PlannedWorkoutStructure) -> bool:
    """Treino de qualidade: tem repetições, zona 4 ou mais, ou trechos de ritmos bem diferentes."""
    steps = [s for s in plan.expanded_steps() if not s.is_rest]
    paces = [s.pace_min_s_per_km for s in steps if s.pace_min_s_per_km]
    return (
        any(isinstance(b, RepeatBlock) for b in plan.blocks)
        or any((s.zone_min or 0) >= HARD_ZONE for s in steps)
        or (bool(paces) and max(paces) > HARD_MARGIN * min(paces))
    )


def _hard_steps(steps: list[StepComparison]) -> list[StepComparison]:
    rated = [s for s in steps if s.pace_status and s.target_pace_min_s_per_km]
    fastest = min((s.target_pace_min_s_per_km for s in rated), default=0)
    return [s for s in rated if s.target_pace_min_s_per_km <= HARD_MARGIN * fastest]


def _bike(rides: list[ActivityOut], z2: tuple[int, int] | None) -> BikeGoal | None:
    if not rides or z2 is None:
        return None
    low, high = z2
    goal = BikeGoal(z2_min_w=low, z2_max_w=high, in_s=0, above_s=0, below_s=0, unmeasured_s=0)
    for ride in rides:
        if not ride.power_seconds:
            goal.unmeasured_s += ride.duration_s
            continue
        for watts, seconds in ride.power_seconds.items():
            if watts < low:
                goal.below_s += seconds
            elif watts > high:
                goal.above_s += seconds
            else:
                goal.in_s += seconds
    return goal


def _easy(runs: list[ActivityOut]) -> EasyRuns | None:
    if not runs:
        return None
    distance = sum(r.distance_m for r in runs)
    duration = sum(r.duration_s for r in runs)
    with_hr = [r for r in runs if r.avg_hr and r.duration_s]
    hr_time = sum(r.duration_s for r in with_hr)
    return EasyRuns(
        count=len(runs),
        distance_m=distance,
        duration_s=duration,
        pace_s_per_km=pace_from(distance, duration),
        avg_hr=sum(r.avg_hr * r.duration_s for r in with_hr) / hr_time if hr_time else None,
    )


def _hard(workouts: list[PlannedVsDone]) -> HardRuns | None:
    if not workouts:
        return None
    by_workout = [_hard_steps((w.comparison and w.comparison.steps) or []) for w in workouts]
    reps = [r for steps in by_workout for r in steps]
    return HardRuns(
        count=len(workouts),
        unmeasured=sum(not steps for steps in by_workout),
        reps=len(reps),
        reps_in_range=sum(r.pace_status == "in_range" for r in reps),
        reps_fast=sum(r.pace_status == "fast" for r in reps),
        reps_slow=sum(r.pace_status == "slow" for r in reps),
        rep_pace_s_per_km=pace_from(
            sum(r.actual_distance_m for r in reps), sum(r.actual_duration_s for r in reps)
        ),
    )


def build_goals(
    workouts: list[PlannedVsDone], activities: list[ActivityOut], z2: tuple[int, int] | None
) -> WeekGoals:
    """Corridas sem plano ficam de fora: não dá para saber se eram rodagem ou tiro."""
    runs = [w for w in workouts if w.activity and w.planned.sport == "run"]
    hard = [w for w in runs if is_hard_run(w.planned.structure)]
    easy = [w.activity for w in runs if w not in hard and w.activity]
    return WeekGoals(
        bike=_bike([a for a in activities if a.sport == "bike"], z2),
        easy_runs=_easy(easy),
        hard_runs=_hard(hard),
    )

"""Estatísticas do histórico: aderência e precisão de distância e pace."""

from __future__ import annotations

import datetime as dt
from collections import Counter

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import PlannedWorkout
from app.schemas.comparison import PaceCounts, TrainingStats
from app.services.week import build_days, summarize_week, week_bounds


def build_stats(db: Session, today: dt.date | None = None) -> TrainingStats:
    today = today or dt.date.today()
    first = db.scalar(select(func.min(PlannedWorkout.scheduled_date)))
    weeks = []
    if first is not None and first <= today:
        start, _ = week_bounds(first)
        _, end = week_bounds(today)
        days = build_days(db, start, end, today)
        weeks = [summarize_week(days[i : i + 7]) for i in range(0, len(days), 7)]

    # Treinos ainda por vir não entram na precisão.
    past = [w for week in weeks for d in week.days for w in d.workouts if w.status != "planned"]
    compared = [w.comparison for w in past if w.comparison]
    ratios = [c.distance_ratio for c in compared if c.distance_ratio is not None]

    # Com voltas alinhadas conta cada passo; senão, o pace geral do treino.
    pace = Counter(
        status
        for c in compared
        for status in ([s.pace_status for s in c.steps] if c.steps else [c.pace_status])
        if status is not None
    )

    scores = [c.adherence_pct for c in compared] + [0.0 for w in past if w.status == "missed"]
    return TrainingStats(
        planned_workouts=len(past),
        done=sum(w.status == "done" for w in past),
        partial=sum(w.status == "partial" for w in past),
        missed=sum(w.status == "missed" for w in past),
        planned_distance_m=sum(w.planned.total_distance_m for w in past),
        matched_distance_m=sum(c.actual_distance_m for c in compared),
        adherence_pct=round(sum(scores) / len(scores), 1) if scores else None,
        distance_error_pct=round(100 * sum(abs(r - 1) for r in ratios) / len(ratios), 1)
        if ratios
        else None,
        pace=PaceCounts(**pace),
        weeks=list(reversed(weeks)),
    )

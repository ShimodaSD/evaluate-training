from __future__ import annotations

import datetime as dt
from collections.abc import Sequence
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.orm.interfaces import ORMOption

from app.models import Activity
from app.schemas.activity import ParsedActivity, Sport

_SPORT_KEYWORDS: tuple[tuple[Sport, tuple[str, ...]], ...] = (
    ("swim", ("swim",)),
    ("bike", ("cycl", "bik", "ride")),
    ("run", ("run",)),
)


# Tirados dos registros do FIT; None nas atividades importadas antes de cada um existir.
SECOND_BY_SECOND = ("power_seconds", "hr_power_blocks", "best_efforts")


def normalize_sport(raw: str | None) -> Sport:
    """Mapeia o esporte do arquivo ou da Garmin ("running", "Biking", "lap_swimming"...)."""
    if raw is None:
        return "run"  # GPX sem <type>: o app nasceu só para corrida
    value = raw.lower()
    return next((s for s, words in _SPORT_KEYWORDS if any(w in value for w in words)), "other")


def find_by_start_time(db: Session, start_time: dt.datetime) -> Activity | None:
    return db.scalar(select(Activity).where(Activity.start_time == start_time))


def save_activity(
    db: Session,
    parsed: ParsedActivity,
    *,
    source: str,
    timezone: str,
    file_name: str | None = None,
    external_id: str | None = None,
) -> Activity | None:
    """Salva a atividade; retorna None se já existir uma com o mesmo início."""
    existing = find_by_start_time(db, parsed.start_time)
    if existing is not None:
        # Importada antes de o app ler os dados segundo a segundo: completa sem duplicar.
        for field in SECOND_BY_SECOND:
            if getattr(existing, field) is None and getattr(parsed, field) is not None:
                setattr(existing, field, getattr(parsed, field))
        db.commit()
        return None
    activity = Activity(
        source=source,
        external_id=external_id,
        file_name=file_name,
        start_time=parsed.start_time,
        activity_date=parsed.start_time.astimezone(ZoneInfo(timezone)).date(),
        distance_m=parsed.distance_m,
        duration_s=parsed.duration_s,
        avg_hr=parsed.avg_hr,
        max_hr=parsed.max_hr,
        avg_power_w=parsed.avg_power_w,
        **{field: getattr(parsed, field) for field in SECOND_BY_SECOND},
        sport=normalize_sport(parsed.sport),
        laps=[lap.model_dump(mode="json", exclude_computed_fields=True) for lap in parsed.laps],
    )
    db.add(activity)
    db.commit()
    db.refresh(activity)
    return activity


def list_activities(
    db: Session,
    start: dt.date | None = None,
    end: dt.date | None = None,
    options: Sequence[ORMOption] = (),
) -> list[Activity]:
    query = select(Activity).options(*options).order_by(Activity.start_time)
    if start:
        query = query.where(Activity.activity_date >= start)
    if end:
        query = query.where(Activity.activity_date <= end)
    return list(db.scalars(query))

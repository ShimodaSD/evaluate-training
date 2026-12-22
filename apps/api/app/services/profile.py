from __future__ import annotations

from sqlalchemy.orm import Session

from app.models import AthleteProfile


def get_profile(db: Session) -> AthleteProfile:
    return db.get(AthleteProfile, 1) or AthleteProfile(id=1)


def update_profile(db: Session, **fields: object) -> None:
    profile = get_profile(db)
    for name, value in fields.items():
        setattr(profile, name, value)
    db.add(profile)
    db.commit()

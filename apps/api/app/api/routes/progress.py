import datetime as dt
from zoneinfo import ZoneInfo

from fastapi import APIRouter, status

from app.api.deps import AppSettings, BikeZ2, DbSession
from app.schemas.progress import BikeZ2In, HrMaxIn, RaceIn, RaceReport, ZonesReport
from app.services.profile import update_profile
from app.services.race import build_race
from app.services.zones import build_zones

router = APIRouter(tags=["evolução"])


@router.get("/zones", response_model=ZonesReport)
def zones(db: DbSession, settings: AppSettings, bike_z2: BikeZ2) -> ZonesReport:
    """Z2 da bike estimada pelos pedais, faixas de FC da corrida e watts na mesma FC por mês."""
    return build_zones(db, dt.datetime.now(ZoneInfo(settings.timezone)).date(), bike_z2)


@router.put("/zones/bike-z2", status_code=status.HTTP_204_NO_CONTENT)
def confirm_bike_z2(body: BikeZ2In, db: DbSession) -> None:
    """Confirma a faixa de Z2 da bike. Vale no lugar da que estiver no .env."""
    update_profile(db, z2_min_w=body.min_w, z2_max_w=body.max_w)


@router.put("/zones/hr-max", status_code=status.HTTP_204_NO_CONTENT)
def set_hr_max(body: HrMaxIn, db: DbSession) -> None:
    """FC máxima na corrida. Sem valor, volta a usar a maior das atividades."""
    update_profile(db, hr_max=body.hr_max)


@router.get("/race", response_model=RaceReport)
def race(db: DbSession, settings: AppSettings) -> RaceReport:
    """Prova escolhida, tempo previsto hoje e o que mais limita."""
    return build_race(db, dt.datetime.now(ZoneInfo(settings.timezone)).date())


@router.put("/race", status_code=status.HTTP_204_NO_CONTENT)
def set_race(body: RaceIn, db: DbSession) -> None:
    update_profile(
        db, race_distance_m=body.distance_m, race_date=body.date, race_goal_s=body.goal_s
    )

from fastapi import APIRouter

from app.api.deps import AppSettings, BikeZ2, DbSession
from app.schemas.comparison import TrainingStats
from app.services.stats import build_stats

router = APIRouter(prefix="/stats", tags=["estatísticas"])


@router.get("", response_model=TrainingStats)
def training_stats(db: DbSession, settings: AppSettings, bike_z2: BikeZ2) -> TrainingStats:
    """Aderência e precisão (distância e pace) de todo o histórico, semana a semana."""
    return build_stats(db, settings.week_start_weekday, z2=bike_z2)

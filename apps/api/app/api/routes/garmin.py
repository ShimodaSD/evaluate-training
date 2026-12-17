import datetime as dt
from zoneinfo import ZoneInfo

from fastapi import APIRouter, HTTPException, status

from app.api.deps import AppSettings, DbSession
from app.core.config import Settings
from app.integrations.garmin.client import GarminClient, GarminError
from app.schemas.activity import UploadResult
from app.schemas.wellness import WellnessReport
from app.services.garmin_sync import sync_garmin
from app.services.wellness import fetch_wellness

router = APIRouter(prefix="/garmin", tags=["garmin"])


def _client(settings: Settings) -> GarminClient:
    if not settings.garmin_personal_api_key:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "Configure GARMIN_PERSONAL_API_KEY no arquivo .env"
        )
    return GarminClient(
        settings.garmin_personal_api_key.get_secret_value(), settings.garmin_base_url
    )


@router.post("/sync", response_model=UploadResult)
def sync(
    db: DbSession,
    settings: AppSettings,
    start: dt.date | None = None,
    end: dt.date | None = None,
) -> UploadResult:
    """Importa as corridas do Garmin Connect (padrão: últimos 7 dias)."""
    end = end or dt.date.today()
    start = start or end - dt.timedelta(days=7)
    try:
        with _client(settings) as client:
            return sync_garmin(db, client, start, end, settings.timezone)
    except GarminError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(exc)) from exc


@router.get("/wellness", response_model=WellnessReport)
def wellness(settings: AppSettings) -> WellnessReport:
    """Saúde e prontidão de hoje (VFC, FC de repouso, sono, Body Battery, estresse)."""
    today = dt.datetime.now(ZoneInfo(settings.timezone)).date()
    try:
        with _client(settings) as client:
            return fetch_wellness(client, today)
    except GarminError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(exc)) from exc

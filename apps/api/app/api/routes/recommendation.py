import datetime as dt
from typing import Literal
from zoneinfo import ZoneInfo

from fastapi import APIRouter, HTTPException, status

from app.api.deps import AppSettings, BikeZ2, DbSession, LLMClient
from app.api.routes.garmin import garmin_client
from app.integrations.garmin.client import GarminError
from app.schemas.recommendation import TodayRecommendationOut
from app.services.llm import LLMError
from app.services.recommendation import collect_garmin_stats, recommend_today
from app.services.week import build_week_summary

router = APIRouter(prefix="/recommendation", tags=["recomendação"])


@router.post("/today", response_model=TodayRecommendationOut)
def today_recommendation(
    db: DbSession,
    settings: AppSettings,
    bike_z2: BikeZ2,
    client: LLMClient,
    sport: Literal["run", "bike"] = "bike",
) -> TodayRecommendationOut:
    """Treino de hoje sugerido pela IA com sono, HRV, carga e o plano da semana."""
    today = dt.datetime.now(ZoneInfo(settings.timezone)).date()
    try:
        stats, unavailable = collect_garmin_stats(db, lambda: garmin_client(settings), today)
        week = build_week_summary(db, today, settings.week_start_weekday, z2=bike_z2)
        result = recommend_today(client, settings.anthropic_model, today, sport, stats, week)
    except (GarminError, LLMError) as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(exc)) from exc
    return TodayRecommendationOut(**result.model_dump(), unavailable=unavailable)

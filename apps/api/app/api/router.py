from fastapi import APIRouter

from app.api.routes import (
    activities,
    garmin,
    health,
    planned_workouts,
    progress,
    recommendation,
    stats,
    weeks,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(planned_workouts.router)
api_router.include_router(activities.router)
api_router.include_router(weeks.router)
api_router.include_router(stats.router)
api_router.include_router(progress.router)
api_router.include_router(garmin.router)
api_router.include_router(recommendation.router)

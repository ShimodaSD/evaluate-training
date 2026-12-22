from typing import Annotated

import anthropic
from fastapi import Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.session import get_db
from app.services.profile import get_profile

DbSession = Annotated[Session, Depends(get_db)]
AppSettings = Annotated[Settings, Depends(get_settings)]


def get_llm_client(settings: AppSettings) -> anthropic.Anthropic:
    if not settings.anthropic_api_key:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "Configure ANTHROPIC_API_KEY no arquivo .env"
        )
    return anthropic.Anthropic(api_key=settings.anthropic_api_key.get_secret_value())


def get_bike_z2(db: DbSession, settings: AppSettings) -> tuple[int, int] | None:
    """A faixa confirmada na tela vale mais que a do .env."""
    profile = get_profile(db)
    if profile.z2_min_w is None or profile.z2_max_w is None:
        return settings.bike_z2
    return profile.z2_min_w, profile.z2_max_w


BikeZ2 = Annotated[tuple[int, int] | None, Depends(get_bike_z2)]
LLMClient = Annotated[anthropic.Anthropic, Depends(get_llm_client)]

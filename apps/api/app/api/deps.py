from typing import Annotated

import anthropic
from fastapi import Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.session import get_db

DbSession = Annotated[Session, Depends(get_db)]
AppSettings = Annotated[Settings, Depends(get_settings)]


def get_llm_client(settings: AppSettings) -> anthropic.Anthropic:
    if not settings.anthropic_api_key:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "Configure ANTHROPIC_API_KEY no arquivo .env"
        )
    return anthropic.Anthropic(api_key=settings.anthropic_api_key.get_secret_value())


LLMClient = Annotated[anthropic.Anthropic, Depends(get_llm_client)]

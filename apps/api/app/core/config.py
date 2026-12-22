from __future__ import annotations

from functools import lru_cache

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuração da aplicação, lida de variáveis de ambiente ou do arquivo .env."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Evaluate Training API"
    version: str = "0.1.0"
    api_prefix: str = "/api"
    database_url: str = "postgresql+psycopg://training:training@localhost:5432/training"
    cors_origins: list[str] = ["http://localhost:5173"]
    timezone: str = "America/Sao_Paulo"
    log_file: str = "logs/api.log"
    # Dia em que a semana de treino começa (0 = segunda ... 6 = domingo).
    week_start_weekday: int = Field(default=1, ge=0, le=6)

    # Sua Zona 2 na bike, em watts. Sem os dois valores, o tempo em Z2 não é calculado.
    bike_z2_min_w: int | None = Field(default=None, gt=0)
    bike_z2_max_w: int | None = Field(default=None, gt=0)

    # Garmin Connect Personal API: chave criada em
    # https://connect.garmin.com/app/settings/personalApiToken
    garmin_base_url: str = "https://personal.connectapi.garmin.com"
    garmin_personal_api_key: SecretStr | None = None

    # Avaliação da semana e treino de hoje com o Claude (https://platform.claude.com)
    anthropic_api_key: SecretStr | None = None
    anthropic_model: str = "claude-haiku-5-5"

    # Variável vazia no .env conta como não definida.
    _empty_as_none = field_validator("bike_z2_min_w", "bike_z2_max_w", mode="before")(
        lambda value: value or None
    )

    @model_validator(mode="after")
    def _z2_range(self) -> Settings:
        if (self.bike_z2_min_w is None) != (self.bike_z2_max_w is None):
            raise ValueError("defina BIKE_Z2_MIN_W e BIKE_Z2_MAX_W juntos")
        if self.bike_z2 and self.bike_z2[0] >= self.bike_z2[1]:
            raise ValueError("BIKE_Z2_MIN_W precisa ser menor que BIKE_Z2_MAX_W")
        return self

    @property
    def bike_z2(self) -> tuple[int, int] | None:
        if self.bike_z2_min_w is None or self.bike_z2_max_w is None:
            return None
        return self.bike_z2_min_w, self.bike_z2_max_w

    @property
    def garmin_configured(self) -> bool:
        return bool(
            self.garmin_personal_api_key and self.garmin_personal_api_key.get_secret_value()
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()

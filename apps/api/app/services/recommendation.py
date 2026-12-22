"""Treino recomendado para hoje a partir dos dados da Garmin e da semana planejada."""

from __future__ import annotations

import datetime as dt
import json
import logging
from collections.abc import Callable

import anthropic
from sqlalchemy.orm import Session

from app.integrations.garmin.client import GarminAuthError, GarminClient, GarminError
from app.schemas.comparison import WeekSummary
from app.schemas.recommendation import TodayRecommendation
from app.services.llm import parse
from app.services.wellness import load_report

log = logging.getLogger("app.garmin")

WELLNESS_DAYS = 7
LOAD_DAYS = 28
ACTIVITY_KEYS = (
    "activityName",
    "startTimeLocal",
    "activityType",
    "distance",
    "duration",
    "averageHR",
    "maxHR",
    "avgPower",
    "normPower",
    "aerobicTrainingEffect",
    "anaerobicTrainingEffect",
    "trainingEffectLabel",
    "activityTrainingLoad",
)


SYSTEM_PROMPT = """Você é um treinador de endurance experiente recomendando o treino de HOJE
para um amador de corrida, ciclismo e natação. Você recebe, em JSON:
- "garmin": "saude" traz a prontidão calculada, os sinais do dia (HRV, FC de repouso, sono, body
  battery, estresse), as faixas pessoais, o VO2max e os últimos dias; "atividades" traz as
  últimas 4 semanas com carga e training effect. Fontes ausentes aparecem em "indisponivel".
- "esporte": o esporte que o atleta quer treinar hoje (bike ou run). Recomende SÓ esse
  esporte (ou descanso, sport "rest", se a prontidão for baixa).
- "semana": o plano da semana (início na terça) com o planejado x realizado, paces em s/km.

Objetivo de cada esporte para este atleta:
- Ciclismo: só manter a Zona 2 e acumular carga aeróbica, com potência estável. Nunca
  recomende intensidade na bike.
- Corrida: desenvolvimento aeróbico e anaeróbico (rodagens de base e tiros/intervalados).

Regras:
1. Avalie a prontidão (alta, moderada, baixa) pelo sono, HRV em relação à linha de base, FC de
   repouso, body battery, estresse e carga recente.
2. Se há treino planejado para hoje no esporte pedido, parta dele: mantenha se a prontidão
   permite, ou diga como reduzir. Sem plano para hoje, sugira o que encaixa no que falta da semana.
3. Prontidão baixa: descanso ou treino regenerativo curto (sport "rest" no descanso).
4. Corrida em min:ss/km; ciclismo é indoor com medidor de potência, então dê alvos em watts
   e zona (sem FTP conhecido, baseie os watts nos pedais Z2 recentes); natação em min:ss/100m.
5. Escreva em português do Brasil, texto simples, sem Markdown. Em "reason", cite os números
   que pesaram (ex.: "HRV 42 ms, abaixo da base de 50"). Não invente dados que não vieram e não
   dê conselho médico."""


def collect_garmin_stats(
    db: Session, client_factory: Callable[[], GarminClient], today: dt.date
) -> tuple[dict, list[str]]:
    """Saúde (a mesma da página Saúde, lida do banco) e carga das últimas 4 semanas.

    A fonte que falhar vira 'indisponível'; só chave recusada interrompe a recomendação.
    """
    stats: dict = {}
    unavailable: list[str] = []
    try:
        report = load_report(db, today, today, client_factory).model_dump(mode="json")
        report["days"] = report["days"][-WELLNESS_DAYS:]
        stats["saude"] = report
    except GarminAuthError:
        raise
    except GarminError as exc:
        log.warning("Garmin sem dados de saúde: %s", exc)
        unavailable.append("saúde")
    try:
        with client_factory() as client:
            activities = client.search_activities(today - dt.timedelta(days=LOAD_DAYS), today)
        stats["atividades"] = [{k: a[k] for k in ACTIVITY_KEYS if k in a} for a in activities]
    except GarminAuthError:
        raise
    except GarminError as exc:
        log.warning("Garmin sem atividades: %s", exc)
        unavailable.append("atividades")
    stats["indisponivel"] = unavailable
    return stats, unavailable


def recommend_today(
    client: anthropic.Anthropic,
    model: str,
    today: dt.date,
    sport: str,
    stats: dict,
    week: WeekSummary,
) -> TodayRecommendation:
    payload = json.dumps(
        {
            "hoje": today.isoformat(),
            "esporte": sport,
            "garmin": stats,
            "semana": week.model_dump(mode="json"),
        },
        ensure_ascii=False,
    )
    return parse(client, model, SYSTEM_PROMPT, payload, TodayRecommendation)

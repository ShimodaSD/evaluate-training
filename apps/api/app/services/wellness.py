"""Saúde e recuperação a partir dos dados diários da Garmin.

Compara a manhã de hoje com a linha de base pessoal dos últimos dias e diz se o
corpo está pronto para treinar forte. É orientação de treino, não diagnóstico.
"""

from __future__ import annotations

import datetime as dt
import statistics
import time
from collections import defaultdict
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.integrations.garmin.client import GarminClient
from app.models.wellness import WellnessRecord
from app.schemas.wellness import Readiness, WellnessDay, WellnessReport, WellnessSignal

DAYS = 28
MIN_BASELINE_DAYS = 7
# Antes do relógio sincronizar a noite, só sobra o estresse de ontem: não basta para um veredito.
MIN_SIGNALS = 3
DEFAULT_SLEEP_NEED_S = 8 * 3600
# A Garmin leva ~1 s por leitura: dias lidos há menos disso saem do banco.
FRESH_S = 15 * 60
# shortcut: memória do processo; com vários workers ou reinício, cada um lê de novo uma vez.
_fetched_at: dict[dt.date, float] = {}
FIELDS = (
    "resting_hr",
    "hrv_last_night",
    "hrv_status",
    "hrv_low",
    "hrv_high",
    "sleep_s",
    "sleep_score",
    "sleep_need_s",
    "body_battery_max",
    "stress_avg",
    "steps",
    "vo2max",
)


def _dates(start: dt.date, end: dt.date) -> list[dt.date]:
    return [start + dt.timedelta(days=i) for i in range((end - start).days + 1)]


def _month_end(day: dt.date) -> dt.date:
    return (day.replace(day=28) + dt.timedelta(days=4)).replace(day=1) - dt.timedelta(days=1)


def load_report(
    db: Session,
    day: dt.date,
    today: dt.date,
    client_factory: Callable[[], GarminClient],
) -> WellnessReport:
    """Lê do banco o mês do dia (e os 28 dias da linha de base); só busca na Garmin o que falta.

    Vai à Garmin: a semana atual, dias ainda sem registro e dias lidos antes de terminarem,
    desde que não tenham sido lidos nos últimos 15 minutos.
    """
    low = min(day.replace(day=1), day - dt.timedelta(days=DAYS - 1))
    high = min(_month_end(day), today)
    query = select(WellnessRecord).where(WellnessRecord.date.between(low, high))
    rows = {r.date: r for r in db.scalars(query)}

    week_start = today - dt.timedelta(days=today.weekday())
    now = time.monotonic()
    stale = [
        d
        for d in _dates(low, high)
        if ((r := rows.get(d)) is None or d >= week_start or r.fetched_on <= d)
        and now - _fetched_at.get(d, -FRESH_S) >= FRESH_S
    ]
    if stale:
        with client_factory() as client:
            fetched = fetch_garmin(client, stale[0], stale[-1])
        empty = dict.fromkeys(FIELDS)
        for d in _dates(stale[0], stale[-1]):
            db.merge(WellnessRecord(date=d, fetched_on=today, **{**empty, **fetched.get(d, {})}))
            _fetched_at[d] = now
        try:
            db.commit()
        except IntegrityError:
            # Outra requisição (ex.: pré-carga do dia anterior) gravou os mesmos dias antes.
            db.rollback()
        rows = {r.date: r for r in db.scalars(query)}
    return build_report(day, list(rows.values()))


def fetch_garmin(client: GarminClient, start: dt.date, end: dt.date) -> dict[dt.date, dict]:
    """Dados diários de start a end, em blocos de 28 dias (o tamanho que a Garmin já atende)."""
    days: dict[dt.date, dict] = defaultdict(dict)
    while start <= end:
        stop = min(end, start + dt.timedelta(days=DAYS - 1))
        for d, fields in _fetch_block(client, start, stop).items():
            days[d].update(fields)
        start = stop + dt.timedelta(days=1)
    return days


def _fetch_block(client: GarminClient, start: dt.date, end: dt.date) -> dict[dt.date, dict]:
    period = {"startDate": start.isoformat(), "endDate": end.isoformat()}
    # As 4 consultas são independentes: em paralelo, a página espera ~1 em vez de 4.
    with ThreadPoolExecutor(max_workers=4) as pool:
        summaries, hrv, sleep, vo2max = (
            pool.submit(client.get_json, path, params)
            for path, params in (
                ("/usersummary-service/v2/dailysummaries", period),
                (f"/hrv-service/hrv/daily/{start}/{end}", None),
                ("/sleep-service/sleep/dailySleepSummariesByDate", period),
                (f"/metrics-service/metrics/maxmet/daily/{start}/{end}", None),
            )
        )
        return parse_garmin(
            summaries=summaries.result(),
            hrv=hrv.result(),
            sleep=sleep.result(),
            vo2max=vo2max.result(),
        )


def _get(data: Any, *keys: str) -> Any:
    for key in keys:
        data = data.get(key) if isinstance(data, dict) else None
    return data


def _dated(items: Any) -> list[dict]:
    """Noites sem sono registrado vêm sem calendarDate: não há o que aproveitar."""
    return [i for i in items or [] if isinstance(i, dict) and i.get("calendarDate")]


def parse_garmin(*, summaries: Any, hrv: Any, sleep: Any, vo2max: Any) -> dict[dt.date, dict]:
    """Junta as 4 respostas da Garmin em campos de WellnessRecord por dia."""
    rows: dict[str, dict[str, Any]] = defaultdict(dict)
    for s in _dated(_get(summaries, "data")):
        rows[s["calendarDate"]].update(
            resting_hr=_get(s, "heartRate", "restingValue"),
            stress_avg=_get(s, "stress", "avgLevel"),
            body_battery_max=_get(s, "bodyBattery", "maxValue"),
            steps=_get(s, "movement", "steps", "value"),
        )
    for h in _dated(_get(hrv, "hrvSummaries")):
        rows[h["calendarDate"]].update(
            hrv_last_night=h.get("lastNightAvg"),
            hrv_status=h.get("status"),
            hrv_low=_get(h, "baseline", "balancedLow"),
            hrv_high=_get(h, "baseline", "balancedUpper"),
        )
    # O sono vem na data em que você acordou: o registro de hoje é a noite passada.
    for s in _dated(sleep):
        need_min = _get(s, "sleepNeed", "actual")
        rows[s["calendarDate"]].update(
            sleep_s=s.get("sleepTimeSeconds"),
            sleep_score=_get(s, "sleepScores", "overall", "value"),
            sleep_need_s=need_min * 60 if need_min else None,
        )
    for v in _dated([_get(item, "generic") for item in vo2max or []]):
        rows[v["calendarDate"]]["vo2max"] = v.get("vo2MaxPreciseValue")
    return {dt.date.fromisoformat(d): r for d, r in rows.items()}


def _hours(seconds: int) -> str:
    return f"{seconds // 3600}h{seconds % 3600 // 60:02d}"


def _hrv_signal(day: WellnessDay, hrv_range: tuple[int, int] | None) -> WellnessSignal | None:
    if day.hrv_last_night is None or day.hrv_status is None:
        return None
    faixa = f" (sua faixa: {hrv_range[0]}–{hrv_range[1]} ms)" if hrv_range else ""
    value = f"{day.hrv_last_night} ms na última noite{faixa}"
    if day.hrv_status == "BALANCED":
        return WellnessSignal(key="hrv", level="good", message=f"VFC equilibrada: {value}.")
    if day.hrv_status == "UNBALANCED":
        return WellnessSignal(key="hrv", level="warning", message=f"VFC desequilibrada: {value}.")
    return WellnessSignal(key="hrv", level="critical", message=f"VFC baixa: {value}.")


def _resting_hr_signal(day: WellnessDay, baseline: float | None) -> WellnessSignal | None:
    if day.resting_hr is None or baseline is None:
        return None
    diff = day.resting_hr - baseline
    text = f"FC de repouso {day.resting_hr} bpm"
    # Não há corte validado; ~5 bpm acima da média é o alerta prático mais citado.
    # Revisão: https://pubmed.ncbi.nlm.nih.gov/18308872/
    if diff < 5:
        return WellnessSignal(
            key="resting_hr", level="good", message=f"{text}, dentro da sua média ({baseline:.0f})."
        )
    message = f"{text}, {diff:.0f} acima da sua média ({baseline:.0f})."
    if diff < 10:
        return WellnessSignal(key="resting_hr", level="warning", message=message)
    return WellnessSignal(
        key="resting_hr", level="critical", message=f"{message} Sinal de fadiga ou doença."
    )


def _sleep_signal(day: WellnessDay) -> WellnessSignal | None:
    if not day.sleep_s or day.sleep_score is None:
        return None
    need = day.sleep_need_s or DEFAULT_SLEEP_NEED_S
    message = f"Sono: {_hours(day.sleep_s)} de {_hours(need)} necessárias (nota {day.sleep_score})."
    # Faixas da nota do sono da Garmin: 80+ bom/excelente, 60–79 razoável, abaixo de 60 ruim.
    score = day.sleep_score
    level = "good" if score >= 80 else "warning" if score >= 60 else "critical"
    return WellnessSignal(key="sleep", level=level, message=message)


def _body_battery_signal(day: WellnessDay) -> WellnessSignal | None:
    if day.body_battery_max is None:
        return None
    value = day.body_battery_max
    # Faixas da Garmin: 76–100 muito alta, 51–75 alta, 0–50 média ou baixa.
    level = "good" if value >= 76 else "warning" if value >= 51 else "critical"
    return WellnessSignal(
        key="body_battery", level=level, message=f"Body Battery chegou a {value} hoje."
    )


def _stress_signal(yesterday: WellnessDay | None) -> WellnessSignal | None:
    # O estresse de hoje ainda está incompleto; o de ontem cobre o dia inteiro.
    if yesterday is None or yesterday.stress_avg is None:
        return None
    value = yesterday.stress_avg
    # Faixas da Garmin: 0–50 repouso ou baixo, 51–75 médio, 76–100 alto.
    level = "good" if value <= 50 else "warning" if value <= 75 else "critical"
    return WellnessSignal(key="stress", level=level, message=f"Estresse médio de ontem: {value}.")


def _readiness(signals: list[WellnessSignal]) -> Readiness | None:
    if len(signals) < MIN_SIGNALS:
        return None
    critical = sum(s.level == "critical" for s in signals)
    warning = sum(s.level == "warning" for s in signals)
    if critical >= 2:
        return "recover"
    if critical == 1 or warning >= 2:
        return "easy"
    return "ready"


def build_report(today: dt.date, records: list[WellnessRecord]) -> WellnessReport:
    """Veredito do dia `today` a partir dos registros salvos (o mês dele e os 28 dias antes)."""
    by_date = {r.date: r for r in records}
    record = by_date.get(today)
    day = _as_day(record) if record else WellnessDay(date=today)

    window_start = today - dt.timedelta(days=DAYS - 1)
    window = sorted((r for r in records if window_start <= r.date <= today), key=lambda r: r.date)
    previous = [r.resting_hr for r in window if r.date < today and r.resting_hr is not None]
    baseline = statistics.median(previous) if len(previous) >= MIN_BASELINE_DAYS else None

    hrv_range = (
        (record.hrv_low, record.hrv_high)
        if record and record.hrv_low is not None and record.hrv_high is not None
        else None
    )
    yesterday = by_date.get(today - dt.timedelta(days=1))

    signals = [
        s
        for s in (
            _hrv_signal(day, hrv_range),
            _resting_hr_signal(day, baseline),
            _sleep_signal(day),
            _body_battery_signal(day),
            _stress_signal(_as_day(yesterday) if yesterday else None),
        )
        if s is not None
    ]

    vo2 = [r.vo2max for r in window if r.vo2max is not None]
    month = sorted(
        (r for r in records if (r.date.year, r.date.month) == (today.year, today.month)),
        key=lambda r: r.date,
    )
    return WellnessReport(
        date=today,
        readiness=_readiness(signals),
        signals=signals,
        resting_hr_baseline=baseline,
        hrv_range=hrv_range,
        vo2max=vo2[-1] if vo2 else None,
        vo2max_change=round(vo2[-1] - vo2[0], 1) if len(vo2) > 1 else None,
        days=[_rated(_as_day(r), baseline) for r in month],
    )


def _rated(day: WellnessDay, baseline: float | None) -> WellnessDay:
    """O dia com o nível de cada métrica; o estresse é o do próprio dia, não o de ontem."""
    signals = (
        _hrv_signal(day, None),
        # shortcut: usa a média do dia escolhido para o mês inteiro; calcular por dia se divergir.
        _resting_hr_signal(day, baseline),
        _sleep_signal(day),
        _body_battery_signal(day),
        _stress_signal(day),
    )
    day.levels = {s.key: s.level for s in signals if s is not None}
    return day


def _as_day(record: WellnessRecord) -> WellnessDay:
    return WellnessDay.model_validate(record, from_attributes=True)

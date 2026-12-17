"""Saúde e recuperação a partir dos dados diários da Garmin.

Compara a manhã de hoje com a linha de base pessoal dos últimos dias e diz se o
corpo está pronto para treinar forte. É orientação de treino, não diagnóstico.
"""

from __future__ import annotations

import datetime as dt
import statistics
from collections import defaultdict
from typing import Any

from app.integrations.garmin.client import GarminClient
from app.schemas.wellness import Readiness, WellnessDay, WellnessReport, WellnessSignal

DAYS = 28
MIN_BASELINE_DAYS = 7
DEFAULT_SLEEP_NEED_S = 8 * 3600


def fetch_wellness(client: GarminClient, today: dt.date, days: int = DAYS) -> WellnessReport:
    start = today - dt.timedelta(days=days - 1)
    period = {"startDate": start.isoformat(), "endDate": today.isoformat()}
    return build_report(
        today,
        summaries=client.get_json("/usersummary-service/v2/dailysummaries", period),
        hrv=client.get_json(f"/hrv-service/hrv/daily/{start}/{today}"),
        sleep=client.get_json("/sleep-service/sleep/dailySleepSummariesByDate", period),
        vo2max=client.get_json(f"/metrics-service/metrics/maxmet/daily/{start}/{today}"),
    )


def _get(data: Any, *keys: str) -> Any:
    for key in keys:
        data = data.get(key) if isinstance(data, dict) else None
    return data


def _dated(items: Any) -> list[dict]:
    """Noites sem sono registrado vêm sem calendarDate: não há o que aproveitar."""
    return [i for i in items or [] if isinstance(i, dict) and i.get("calendarDate")]


def _merge_days(summaries: Any, hrv: Any, sleep: Any) -> list[WellnessDay]:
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
            hrv_last_night=h.get("lastNightAvg"), hrv_status=h.get("status")
        )
    # O sono vem na data em que você acordou: o registro de hoje é a noite passada.
    for s in _dated(sleep):
        need_min = _get(s, "sleepNeed", "actual")
        rows[s["calendarDate"]].update(
            sleep_s=s.get("sleepTimeSeconds"),
            sleep_score=_get(s, "sleepScores", "overall", "value"),
            sleep_need_s=need_min * 60 if need_min else None,
        )
    return [WellnessDay(date=d, **r) for d, r in sorted(rows.items())]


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
    if diff < 3:
        return WellnessSignal(
            key="resting_hr", level="good", message=f"{text}, dentro da sua média ({baseline:.0f})."
        )
    message = f"{text}, {diff:.0f} acima da sua média ({baseline:.0f})."
    if diff < 6:
        return WellnessSignal(key="resting_hr", level="warning", message=message)
    return WellnessSignal(
        key="resting_hr", level="critical", message=f"{message} Sinal de fadiga ou doença."
    )


def _sleep_signal(day: WellnessDay) -> WellnessSignal | None:
    if not day.sleep_s:
        return None
    need = day.sleep_need_s or DEFAULT_SLEEP_NEED_S
    score = f" (nota {day.sleep_score})" if day.sleep_score is not None else ""
    message = f"Sono: {_hours(day.sleep_s)} de {_hours(need)} necessárias{score}."
    ratio = day.sleep_s / need
    level = "good" if ratio >= 0.9 else "warning" if ratio >= 0.75 else "critical"
    return WellnessSignal(key="sleep", level=level, message=message)


def _body_battery_signal(day: WellnessDay) -> WellnessSignal | None:
    if day.body_battery_max is None:
        return None
    value = day.body_battery_max
    level = "good" if value >= 75 else "warning" if value >= 50 else "critical"
    return WellnessSignal(
        key="body_battery", level=level, message=f"Body Battery chegou a {value} hoje."
    )


def _stress_signal(yesterday: WellnessDay | None) -> WellnessSignal | None:
    # O estresse de hoje ainda está incompleto; o de ontem cobre o dia inteiro.
    if yesterday is None or yesterday.stress_avg is None:
        return None
    value = yesterday.stress_avg
    level = "good" if value <= 35 else "warning" if value <= 50 else "critical"
    return WellnessSignal(key="stress", level=level, message=f"Estresse médio de ontem: {value}.")


def _readiness(signals: list[WellnessSignal]) -> Readiness | None:
    if not signals:
        return None
    critical = sum(s.level == "critical" for s in signals)
    warning = sum(s.level == "warning" for s in signals)
    if critical >= 2:
        return "recover"
    if critical == 1 or warning >= 2:
        return "easy"
    return "ready"


def build_report(
    today: dt.date, *, summaries: Any, hrv: Any, sleep: Any, vo2max: Any
) -> WellnessReport:
    days = _merge_days(summaries, hrv, sleep)
    by_date = {d.date: d for d in days}
    day = by_date.get(today, WellnessDay(date=today))

    previous = [d.resting_hr for d in days if d.date < today and d.resting_hr is not None]
    baseline = statistics.median(previous) if len(previous) >= MIN_BASELINE_DAYS else None

    hrv_today = next(
        (h for h in _get(hrv, "hrvSummaries") or [] if h.get("calendarDate") == today.isoformat()),
        None,
    )
    low, high = (
        _get(hrv_today, "baseline", "balancedLow"),
        _get(hrv_today, "baseline", "balancedUpper"),
    )
    hrv_range = (low, high) if low is not None and high is not None else None

    signals = [
        s
        for s in (
            _hrv_signal(day, hrv_range),
            _resting_hr_signal(day, baseline),
            _sleep_signal(day),
            _body_battery_signal(day),
            _stress_signal(by_date.get(today - dt.timedelta(days=1))),
        )
        if s is not None
    ]

    vo2 = [
        v for item in vo2max or [] if (v := _get(item, "generic", "vo2MaxPreciseValue")) is not None
    ]
    return WellnessReport(
        date=today,
        readiness=_readiness(signals),
        signals=signals,
        resting_hr_baseline=baseline,
        hrv_range=hrv_range,
        vo2max=vo2[-1] if vo2 else None,
        vo2max_change=round(vo2[-1] - vo2[0], 1) if len(vo2) > 1 else None,
        days=days,
    )

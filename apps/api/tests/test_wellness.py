import datetime as dt

import httpx
import pytest
from fastapi.testclient import TestClient

from app.api.routes import garmin as garmin_route
from app.core.config import Settings, get_settings
from app.integrations.garmin.client import GarminClient
from app.services.wellness import build_report

TODAY = dt.date(2026, 12, 16)


def _day(offset: int) -> str:
    return (TODAY - dt.timedelta(days=offset)).isoformat()


def _payloads(*, rhr_today: int, hrv_status: str, sleep_s: int, battery: int, stress: int):
    # 10 dias de linha de base com FC de repouso 50, mais hoje.
    summaries = {
        "data": [
            {
                "calendarDate": _day(i),
                "heartRate": {"restingValue": rhr_today if i == 0 else 50},
                "stress": {"avgLevel": stress if i == 1 else 20},
                "bodyBattery": {"maxValue": battery if i == 0 else 90},
                "movement": {"steps": {"value": 8000}},
            }
            for i in range(10, -1, -1)
        ]
    }
    hrv = {
        "hrvSummaries": [
            {
                "calendarDate": _day(0),
                "lastNightAvg": 60,
                "status": hrv_status,
                "baseline": {"balancedLow": 55, "balancedUpper": 80},
            }
        ]
    }
    sleep = [
        {"calendarDate": None, "sleepTimeSeconds": None},  # noite sem registro
        {
            "calendarDate": _day(0),
            "sleepTimeSeconds": sleep_s,
            "sleepScores": {"overall": {"value": 70}},
            "sleepNeed": {"actual": 480},
        },
    ]
    vo2 = [
        {"generic": {"vo2MaxPreciseValue": 54.0}},
        {"generic": None, "cycling": {"vo2MaxPreciseValue": 50}},
        {"generic": {"vo2MaxPreciseValue": 55.5}},
    ]
    return {"summaries": summaries, "hrv": hrv, "sleep": sleep, "vo2max": vo2}


def test_dia_bom_libera_treino_forte() -> None:
    report = build_report(
        TODAY,
        **_payloads(rhr_today=50, hrv_status="BALANCED", sleep_s=8 * 3600, battery=95, stress=25),
    )

    assert report.readiness == "ready"
    assert {s.key: s.level for s in report.signals} == {
        "hrv": "good",
        "resting_hr": "good",
        "sleep": "good",
        "body_battery": "good",
        "stress": "good",
    }
    assert report.resting_hr_baseline == 50
    assert report.hrv_range == (55, 80)
    assert (report.vo2max, report.vo2max_change) == (55.5, 1.5)
    assert report.days[-1].sleep_score == 70


def test_sinais_ruins_pedem_recuperacao() -> None:
    report = build_report(
        TODAY,
        **_payloads(rhr_today=57, hrv_status="LOW", sleep_s=5 * 3600, battery=40, stress=60),
    )

    assert report.readiness == "recover"
    levels = {s.key: s.level for s in report.signals}
    assert levels["resting_hr"] == "critical"
    assert levels["sleep"] == "critical"
    assert "7 acima da sua média (50)" in report.signals[1].message


def test_um_sinal_ruim_pede_treino_leve() -> None:
    report = build_report(
        TODAY,
        **_payloads(rhr_today=51, hrv_status="BALANCED", sleep_s=8 * 3600, battery=95, stress=55),
    )

    assert report.readiness == "easy"


def test_sem_dados_nao_inventa_prontidao() -> None:
    report = build_report(TODAY, summaries=None, hrv=None, sleep=None, vo2max=None)

    assert report.readiness is None
    assert report.signals == []


def test_rota_sem_chave(client: TestClient) -> None:
    response = client.get("/api/garmin/wellness")

    assert response.status_code == 400


def test_rota_busca_os_dados_da_garmin(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    payloads = _payloads(
        rhr_today=50, hrv_status="BALANCED", sleep_s=8 * 3600, battery=95, stress=25
    )
    seen: list[str] = []

    def garmin(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        seen.append(path)
        if path.endswith("/token"):
            return httpx.Response(200, text="jwt")
        if "dailysummaries" in path:
            return httpx.Response(200, json=payloads["summaries"])
        if path.startswith("/hrv-service"):
            return httpx.Response(200, json=payloads["hrv"])
        if path.startswith("/sleep-service"):
            return httpx.Response(200, json=payloads["sleep"])
        if path.startswith("/metrics-service"):
            return httpx.Response(200)  # sem VO2 máx: corpo vazio
        return httpx.Response(404)

    settings = Settings(
        _env_file=None, garmin_personal_api_key="chave", garmin_base_url="https://g"
    )
    client.app.dependency_overrides[get_settings] = lambda: settings
    monkeypatch.setattr(
        garmin_route,
        "GarminClient",
        lambda key, url: GarminClient(key, url, transport=httpx.MockTransport(garmin)),
    )

    response = client.get("/api/garmin/wellness")

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["vo2max"] is None
    assert len(seen) == 5  # token + 4 consultas

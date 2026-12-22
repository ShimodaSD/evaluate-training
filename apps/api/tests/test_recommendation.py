import datetime as dt
import json
from zoneinfo import ZoneInfo

import httpx
import pytest
from fastapi.testclient import TestClient

from app.api.routes import garmin as garmin_route
from app.core.config import Settings, get_settings
from app.integrations.garmin.client import GarminClient
from tests.conftest import FakeLLM

BASE = "https://garmin.test"
FAILING_PATH = ""
AI_ANSWER = {
    "readiness": "moderada",
    "sport": "bike",
    "title": "Pedal Z2",
    "duration_min": 60,
    "workout": "60 min em Z2, potência estável.",
    "reason": "HRV 42 ms, abaixo da base.",
}


calls: list[httpx.Request] = []
TODAY = dt.datetime.now(ZoneInfo("America/Sao_Paulo")).date()
HRV = [
    {
        "calendarDate": (TODAY - dt.timedelta(days=n)).isoformat(),
        "lastNightAvg": 42,
        "status": "BALANCED",
    }
    for n in range(28)
]


def _garmin(request: httpx.Request) -> httpx.Response:
    calls.append(request)
    path = request.url.path
    if path.endswith("/token"):
        return httpx.Response(200, text="jwt")
    if path.startswith("/hrv-service/"):
        return httpx.Response(200, json={"hrvSummaries": HRV})
    if path.endswith("/search/activities"):
        return httpx.Response(
            200, json=[{"activityName": "Rodagem", "activityTrainingLoad": 80, "lapCount": 8}]
        )
    if path == FAILING_PATH:
        return httpx.Response(404)
    return httpx.Response(200, json=None)


@pytest.fixture
def garmin(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    settings = Settings(
        _env_file=None,
        garmin_personal_api_key="chave",
        garmin_base_url=BASE,
    )
    client.app.dependency_overrides[get_settings] = lambda: settings
    monkeypatch.setattr(
        garmin_route,
        "GarminClient",
        lambda key, url: GarminClient(key, url, transport=httpx.MockTransport(_garmin)),
    )


def test_recomenda_com_saude_carga_e_plano(client: TestClient, llm: FakeLLM, garmin) -> None:
    llm.answer(json.dumps(AI_ANSWER))

    response = client.post("/api/recommendation/today", params={"sport": "run"})

    assert response.status_code == 200
    body = response.json()
    assert body["title"] == "Pedal Z2"
    assert body["unavailable"] == []
    (call,) = llm.requests
    content = call["messages"][0]["content"]
    assert "42 ms" in content and "activityTrainingLoad" in content
    assert len(json.loads(content)["garmin"]["saude"]["days"]) <= 7
    assert "lapCount" not in content  # só os campos de carga das atividades
    assert '"semana"' in content and '"esporte": "run"' in content
    assert "Nunca" in call["system"] and "recomende intensidade na bike" in call["system"]


def test_fonte_da_garmin_fora_do_ar_nao_trava(
    client: TestClient, llm: FakeLLM, garmin, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setitem(globals(), "FAILING_PATH", "/usersummary-service/v2/dailysummaries")
    llm.answer(json.dumps(AI_ANSWER))

    response = client.post("/api/recommendation/today")

    assert response.json()["unavailable"] == ["saúde"]


def test_sem_garmin_configurada(client: TestClient, llm: FakeLLM) -> None:
    response = client.post("/api/recommendation/today")

    assert response.status_code == 400
    assert llm.requests == []

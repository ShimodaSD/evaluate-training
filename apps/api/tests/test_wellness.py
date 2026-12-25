import datetime as dt
import time

import httpx
import pytest
from fastapi.testclient import TestClient

from app.api.routes import garmin as garmin_route
from app.core.config import Settings, get_settings
from app.integrations.garmin.client import GarminClient
from app.models.wellness import WellnessRecord
from app.services import wellness
from app.services.wellness import FIELDS, build_report, load_report, parse_garmin

TODAY = dt.date(2026, 12, 16)


def _day(offset: int) -> str:
    return (TODAY - dt.timedelta(days=offset)).isoformat()


def _payloads(
    *, rhr_today: int, hrv_status: str, sleep_s: int, battery: int, stress: int, sleep_score=85
):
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
            "sleepScores": {"overall": {"value": sleep_score}},
            "sleepNeed": {"actual": 480},
        },
    ]
    vo2 = [
        {"generic": {"calendarDate": _day(5), "vo2MaxPreciseValue": 54.0}},
        {"generic": None, "cycling": {"vo2MaxPreciseValue": 50}},
        {"generic": {"calendarDate": _day(0), "vo2MaxPreciseValue": 55.5}},
    ]
    return {"summaries": summaries, "hrv": hrv, "sleep": sleep, "vo2max": vo2}


def _report(**payloads) -> object:
    empty = dict.fromkeys(FIELDS)
    records = [
        WellnessRecord(date=d, fetched_on=TODAY, **{**empty, **fields})
        for d, fields in parse_garmin(**payloads).items()
    ]
    return build_report(TODAY, records)


def test_dia_bom_libera_treino_forte() -> None:
    report = _report(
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
    assert report.days[-1].sleep_score == 85


def test_sinais_ruins_pedem_recuperacao() -> None:
    report = _report(
        **_payloads(
            rhr_today=61, hrv_status="LOW", sleep_s=5 * 3600, battery=40, stress=80, sleep_score=50
        ),
    )

    assert report.readiness == "recover"
    levels = {s.key: s.level for s in report.signals}
    assert levels["resting_hr"] == "critical"
    assert levels["sleep"] == "critical"
    assert "11 acima da sua média (50)" in report.signals[1].message
    # A tabela do mês marca cada métrica do dia com as mesmas regras.
    assert report.days[-1].levels == {
        "hrv": "critical",
        "resting_hr": "critical",
        "sleep": "critical",
        "body_battery": "critical",
        "stress": "good",
    }
    assert report.days[-2].levels["stress"] == "critical"


def test_um_sinal_ruim_pede_treino_leve() -> None:
    report = _report(
        **_payloads(rhr_today=51, hrv_status="BALANCED", sleep_s=8 * 3600, battery=95, stress=80),
    )

    assert report.readiness == "easy"


def test_sem_dados_nao_inventa_prontidao() -> None:
    report = _report(summaries=None, hrv=None, sleep=None, vo2max=None)

    assert report.readiness is None
    assert report.signals == []


def test_poucos_sinais_nao_dao_veredito() -> None:
    # Manhã antes de sincronizar o relógio: hoje ainda não tem sono, VFC nem FC.
    payloads = _payloads(
        rhr_today=50, hrv_status="BALANCED", sleep_s=8 * 3600, battery=95, stress=25
    )
    payloads["summaries"]["data"] = payloads["summaries"]["data"][:-1]
    report = _report(summaries=payloads["summaries"], hrv=None, sleep=None, vo2max=None)

    assert [s.key for s in report.signals] == ["stress"]
    assert report.readiness is None


def test_rota_sem_chave(client: TestClient) -> None:
    response = client.get("/api/garmin/wellness")

    assert response.status_code == 400


def test_rota_recusa_dia_futuro(client: TestClient) -> None:
    response = client.get("/api/garmin/wellness", params={"day": "2999-01-01"})

    assert response.status_code == 400
    assert "dia passado" in response.json()["detail"]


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

    response = client.get("/api/garmin/wellness", params={"day": TODAY.isoformat()})

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["date"] == TODAY.isoformat()
    assert body["readiness"] == "ready"
    assert body["vo2max"] is None
    assert seen[0].endswith("/token")
    assert len(seen) in (5, 9)  # token + 4 consultas por bloco de até 28 dias

    seen.clear()
    assert client.get("/api/garmin/wellness", params={"day": TODAY.isoformat()}).status_code == 200
    assert seen == []  # lido há menos de 15 minutos: sai do banco


class FakeGarmin:
    """Cliente falso: devolve os mesmos dados para qualquer período e anota os pedidos de VFC."""

    def __init__(self) -> None:
        self.payloads = _payloads(
            rhr_today=50, hrv_status="BALANCED", sleep_s=8 * 3600, battery=95, stress=25
        )
        self.periods: list[str] = []

    def __enter__(self) -> "FakeGarmin":
        return self

    def __exit__(self, *exc: object) -> None:
        pass

    def get_json(self, path: str, params: dict | None = None) -> object:
        if path.startswith("/hrv-service"):
            self.periods.append(path.removeprefix("/hrv-service/hrv/daily/"))
            return self.payloads["hrv"]
        if "dailysummaries" in path:
            return self.payloads["summaries"]
        if path.startswith("/sleep-service"):
            return self.payloads["sleep"]
        return self.payloads["vo2max"]


def _sem_garmin() -> FakeGarmin:
    raise AssertionError("não devia consultar a Garmin")


def test_salva_no_banco_e_depois_so_atualiza_a_semana_atual(
    db, monkeypatch: pytest.MonkeyPatch
) -> None:
    garmin = FakeGarmin()

    first = load_report(db, TODAY, TODAY, lambda: garmin)
    assert first.readiness == "ready"
    # Mês até hoje na tabela; a leitura cobre também os 28 dias da linha de base.
    assert [d.date for d in first.days] == [dt.date(2026, 12, d) for d in range(1, 17)]
    assert garmin.periods == ["2026-11-19/2026-12-16"]
    assert db.query(WellnessRecord).count() == 28

    # Recarregar logo em seguida sai todo do banco.
    load_report(db, TODAY, TODAY, _sem_garmin)

    # 15 minutos depois: só a semana atual (segunda, 14/12, até hoje).
    later = time.monotonic() + wellness.FRESH_S
    monkeypatch.setattr(wellness.time, "monotonic", lambda: later)
    load_report(db, TODAY, TODAY, lambda: garmin)
    assert garmin.periods[-1] == "2026-12-14/2026-12-16"

    # Semana seguinte: o 16/12 foi lido no próprio dia (incompleto) e é lido de novo.
    monkeypatch.setattr(wellness.time, "monotonic", lambda: later + wellness.FRESH_S)
    load_report(db, dt.date(2026, 12, 22), dt.date(2026, 12, 22), lambda: garmin)
    assert garmin.periods[-1] == "2026-12-16/2026-12-22"


def test_mes_antigo_busca_uma_vez_e_depois_le_so_do_banco(db) -> None:
    garmin = FakeGarmin()
    day = dt.date(2026, 10, 10)

    load_report(db, day, TODAY, lambda: garmin)
    # 13/09 (linha de base) a 31/10, em blocos de até 28 dias.
    assert garmin.periods == ["2026-09-13/2026-10-10", "2026-10-11/2026-10-31"]

    report = load_report(db, day, TODAY, _sem_garmin)
    assert report.date == day
    assert len(report.days) == 31


@pytest.mark.parametrize(
    ("fields", "key", "level"),
    [
        # Bordas das faixas da Garmin e da FC de repouso (média 50).
        ({"stress": 50}, "stress", "good"),
        ({"stress": 51}, "stress", "warning"),
        ({"stress": 76}, "stress", "critical"),
        ({"battery": 76}, "body_battery", "good"),
        ({"battery": 51}, "body_battery", "warning"),
        ({"battery": 50}, "body_battery", "critical"),
        ({"sleep_score": 80}, "sleep", "good"),
        ({"sleep_score": 60}, "sleep", "warning"),
        ({"sleep_score": 59}, "sleep", "critical"),
        ({"rhr_today": 54}, "resting_hr", "good"),
        ({"rhr_today": 55}, "resting_hr", "warning"),
        ({"rhr_today": 60}, "resting_hr", "critical"),
    ],
)
def test_faixas_de_referencia(fields: dict, key: str, level: str) -> None:
    base = {"rhr_today": 50, "hrv_status": "BALANCED", "sleep_s": 8 * 3600, "battery": 95}
    report = _report(**_payloads(**{"stress": 25, **base, **fields}))

    assert {s.key: s.level for s in report.signals}[key] == level
